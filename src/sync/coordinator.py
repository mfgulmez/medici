import logging
import typing
import uuid
from datetime import datetime
from decimal import Decimal

from src.core.config import SyncConfig
from src.core.ports import StoragePort
from src.portfolio.tracker import PortfolioTracker
from src.sync.email_parser import EmailStatementParser
from src.sync.excel_parser import ExcelStatementParser
from src.sync.models import (
    ParsedPortfolio,
    PendingTrade,
    ReconciliationReport,
    SyncLog,
    SyncResult,
)
from src.sync.reconciler import Reconciler
from src.sync.text_parser import TextStatementParser

logger = logging.getLogger(__name__)


class SyncCoordinator:
    """
    Orchestrates statement parsing (Email, Excel/CSV, Text Copy-Paste), reconciliation, and database synchronization.
    """

    def __init__(
        self, config: SyncConfig, storage: StoragePort, tracker: PortfolioTracker
    ):
        self.config = config
        self.storage = storage
        self.tracker = tracker
        self.parser = EmailStatementParser(
            imap_host=config.imap_host,
            imap_port=config.imap_port,
            username=config.imap_username,
            password=config.imap_password,
        )
        self.excel_parser = ExcelStatementParser()
        self.text_parser = TextStatementParser()
        self.reconciler = Reconciler()

    def run_email_sync(self) -> SyncResult:
        """
        Runs the full email sync pipeline.
        Fetches unread emails, parses attachments, reconciles against DB, logs results,
        and saves pending trades.
        """
        started_at = datetime.now()
        errors = []
        parsed_portfolios = []
        parsed_trades = []

        # 1. Fetch unread PDF/XML statements
        attachments = self.parser.fetch_unread_attachments(
            sender_filter="isbank.com.tr"
        )

        # If user forwarded the email to themselves, the sender is their own address
        if self.config.imap_username:
            user_attachments = self.parser.fetch_unread_attachments(
                sender_filter=self.config.imap_username
            )
            attachments.extend(user_attachments)

        # Parse each attachment
        for filename, file_bytes in attachments:
            try:
                # Identify file type based on name or structure
                if filename.lower().endswith(".xml"):
                    trades = self.parser.parse_xml_trade_confirmation(file_bytes)
                    if trades:
                        parsed_trades.extend(trades)
                elif (
                    "hesap" in filename.lower()
                    or "ekstre" in filename.lower()
                    or "portfoy" in filename.lower()
                ):
                    portfolio = self.parser.parse_portfolio_statement(file_bytes)
                    if portfolio:
                        parsed_portfolios.append(portfolio)
                else:
                    # Try both or assume trade confirmation letter
                    trades = self.parser.parse_trade_confirmation(file_bytes)
                    if trades:
                        parsed_trades.extend(trades)
                    else:
                        # Fallback try portfolio statement
                        portfolio = self.parser.parse_portfolio_statement(file_bytes)
                        if portfolio:
                            parsed_portfolios.append(portfolio)
            except Exception as e:
                err_msg = f"Failed parsing {filename}: {str(e)}"
                errors.append(err_msg)
                logger.error(err_msg)

        # 2. Query current local states
        try:
            local_holdings = self.storage.get_holdings()
            local_cash = Decimal(str(self.storage.get_cash_balance()))
            local_trades = self.storage.get_trades()
            try:
                pending_trades = self.storage.get_pending_trades(
                    include_rejected=True
                )  # Still need ignore if port gets imported weirdly, let's see or []
            except TypeError:
                pending_trades = self.storage.get_pending_trades() or []
        except Exception as e:
            err_msg = f"Failed fetching local portfolio state: {str(e)}"
            errors.append(err_msg)
            return SyncResult(
                status="error",
                timestamp=started_at,
                report=ReconciliationReport(),
                errors=errors,
            )

        # Get latest parsed portfolio snapshot if any
        latest_portfolio = parsed_portfolios[-1] if parsed_portfolios else None

        parsed_holdings = latest_portfolio.holdings if latest_portfolio else []
        parsed_cash = latest_portfolio.cash_balance if latest_portfolio else local_cash

        # 3. Reconcile
        report = self.reconciler.reconcile(
            parsed_holdings=parsed_holdings,
            local_holdings=local_holdings,
            parsed_cash=parsed_cash,
            local_cash=local_cash,
            parsed_trades=parsed_trades,
            local_trades=local_trades,
            pending_trades=pending_trades,
        )

        summary_parts = []

        # Process unmatched trades (from email confirmation)
        if report.unmatched_trades:
            # Sort unmatched trades chronologically by date so BUYs execute before SELLs
            report.unmatched_trades.sort(key=lambda t: t.date)
            summary_parts.append(
                f"Found {len(report.unmatched_trades)} unmatched trades."
            )
            for p_trade in report.unmatched_trades:
                if self.config.auto_apply_trades:
                    # Apply trade directly
                    try:
                        self.tracker.record_trade(
                            asset_code=p_trade.asset_code,
                            asset_type=p_trade.asset_type,
                            action=p_trade.action,
                            quantity=p_trade.quantity,
                            price=p_trade.price,
                            notes=p_trade.notes or "Auto-sync from email",
                            timestamp=p_trade.date,
                            is_sync=True,
                        )
                        logger.info(
                            f"Auto-applied trade: {p_trade.action.value} {p_trade.quantity} {p_trade.asset_code}"
                        )
                    except Exception as e:
                        errors.append(
                            f"Auto-apply trade failed for {p_trade.asset_code}: {e}"
                        )
                else:
                    # Save trade as pending verification
                    pending_id = uuid.uuid4().hex[:12]
                    pending = PendingTrade(
                        id=pending_id,
                        asset_code=p_trade.asset_code,
                        asset_type=p_trade.asset_type,
                        action=p_trade.action,
                        quantity=p_trade.quantity,
                        price=p_trade.price,
                        date=p_trade.date,
                        source="email_parse",
                        status="pending",
                        created_at=datetime.now(),
                    )
                    try:
                        self.storage.save_pending_trade(pending)
                    except Exception as e:
                        errors.append(f"Failed to save pending trade: {e}")

        # Update cash balance if we parsed a new cash statement and config allows or difference exists
        if latest_portfolio and abs(report.cash_diff) > Decimal("0.01"):
            if self.config.auto_apply_trades:
                try:
                    self.storage.set_cash_balance(parsed_cash)
                    summary_parts.append(
                        f"Updated cash balance to {parsed_cash} TL (Diff: {report.cash_diff:+})."
                    )
                except Exception as e:
                    errors.append(f"Failed to update cash balance: {e}")
            else:
                summary_parts.append(
                    f"Cash mismatch detected: {report.cash_diff:+} TL."
                )

        # Log portfolio drift stats
        if report.quantity_diffs:
            summary_parts.append(
                f"Detected quantity differences in {len(report.quantity_diffs)} assets."
            )
        if report.new_holdings:
            summary_parts.append(
                f"New positions found: {', '.join([h.asset_code for h in report.new_holdings])}."
            )

        summary = (
            " ".join(summary_parts)
            if summary_parts
            else "Sync completed. No changes detected."
        )
        status = (
            "error"
            if errors and not summary_parts
            else ("partial" if errors else "success")
        )

        # Save Sync Log to DB
        completed_at = datetime.now()
        sync_log = SyncLog(
            source="email",
            status=status,
            started_at=started_at,
            completed_at=completed_at,
            summary=summary,
            error_detail="\n".join(errors) if errors else "",
        )
        try:
            self.storage.save_sync_log(sync_log)
        except Exception as e:
            logger.error(f"Failed saving sync log: {e}")

        return SyncResult(
            status=status, timestamp=completed_at, report=report, errors=errors
        )

    def run_browser_sync(self, status_callback: typing.Any = None) -> SyncResult:
        """
        Launches live Playwright browser scraper, waits for 2FA approval, scrapes accounts & portfolio,
        reconciles against DB, and applies changes.
        """
        started_at = datetime.now()
        from src.sync.browser_sync import BrowserStatementScraper

        scraper = BrowserStatementScraper(
            customer_id=self.config.isbank_customer_id,
            password=self.config.isbank_password,
            headless=self.config.browser_headless,
            browser_mode=self.config.browser_mode,
            chrome_profile_dir=self.config.chrome_profile_dir,
        )
        parsed = scraper.scrape_portfolio(status_callback=status_callback)

        if not parsed or (not parsed.holdings and parsed.cash_balance == 0):
            return SyncResult(
                status="error",
                timestamp=started_at,
                report=ReconciliationReport(),
                errors=[
                    "Tarayıcı eşitlemesi başarısız oldu veya portföy verisi okunamadı."
                ],
            )

        return self._reconcile_and_apply(
            parsed, source="browser", started_at=started_at
        )

    def run_excel_sync(self, file_bytes: bytes, filename: str) -> SyncResult:
        """
        Processes uploaded Excel or CSV statement, reconciles against DB, and applies changes.
        """
        started_at = datetime.now()
        parsed = self.excel_parser.parse_excel_statement(file_bytes, filename)
        if not parsed:
            return SyncResult(
                status="error",
                timestamp=started_at,
                report=ReconciliationReport(),
                errors=[f"Dosya okunamadı veya geçerli döküm bulunamadı: {filename}"],
            )

        return self._reconcile_and_apply(parsed, source="excel", started_at=started_at)

    def run_text_sync(self, raw_text: str) -> SyncResult:
        """
        Processes copy-pasted text from İş Bankası UI, reconciles against DB, and applies changes.
        """
        started_at = datetime.now()
        parsed = self.text_parser.parse_text_statement(raw_text)
        if not parsed or (not parsed.holdings and parsed.cash_balance == 0):
            return SyncResult(
                status="error",
                timestamp=started_at,
                report=ReconciliationReport(),
                errors=[
                    "Yapıştırılan metinde geçerli fon veya nakit bakiyesi bulunamadı."
                ],
            )

        return self._reconcile_and_apply(
            parsed, source="copy_paste", started_at=started_at
        )

    def _reconcile_and_apply(
        self, parsed: ParsedPortfolio, source: str, started_at: datetime
    ) -> SyncResult:
        errors = []
        summary_parts = []
        pending_count = 0

        try:
            local_holdings = self.storage.get_holdings()
            local_cash = Decimal(str(self.storage.get_cash_balance()))
            local_trades = self.storage.get_trades()
            try:
                pending_trades = self.storage.get_pending_trades(
                    include_rejected=True
                )  # Still need ignore if port gets imported weirdly, let's see or []
            except TypeError:
                pending_trades = self.storage.get_pending_trades() or []
        except Exception as e:
            return SyncResult(
                status="error",
                timestamp=started_at,
                report=ReconciliationReport(),
                errors=[f"Local DB error: {e}"],
            )

        report = self.reconciler.reconcile(
            parsed_holdings=parsed.holdings,
            local_holdings=local_holdings,
            parsed_cash=parsed.cash_balance,
            local_cash=local_cash,
            parsed_trades=[],
            local_trades=local_trades,
            pending_trades=pending_trades,
        )

        # Apply holdings / cash updates if allowed by configuration
        if (
            self.config.auto_apply_trades
            and parsed.cash_balance > 0
            and abs(report.cash_diff) > Decimal("0.01")
        ):
            try:
                self.storage.set_cash_balance(parsed.cash_balance)
                summary_parts.append(
                    f"Nakit bakiyesi {parsed.cash_balance} TL olarak güncellendi."
                )
            except Exception as e:
                errors.append(f"Nakit güncelleme hatası: {e}")

        # Process reconciliation diffs to trades/pending trades
        from src.core.models import AssetType, TradeAction

        parsed_map = {h.asset_code: h for h in parsed.holdings}
        local_map = {lh.asset_code: lh for lh in local_holdings}

        def handle_trade(
            asset_code: str,
            asset_type: AssetType,
            action: TradeAction,
            quantity: Decimal,
            price: Decimal,
        ) -> None:
            nonlocal pending_count
            now = datetime.now()
            if self.config.auto_apply_trades:
                # Check for duplicates in local_trades within 24 hours
                dup_local = False
                for lt in local_trades:
                    if lt.asset_code == asset_code and lt.action == action:
                        if abs(lt.quantity - quantity) <= Decimal("0.0001"):
                            lt_date = lt.date.replace(tzinfo=None) if lt.date else now
                            if abs((now - lt_date).total_seconds()) < 86400:
                                dup_local = True
                                break
                if not dup_local:
                    try:
                        self.tracker.record_trade(
                            asset_code=asset_code,
                            asset_type=asset_type,
                            action=action,
                            quantity=quantity,
                            price=price,
                            notes=f"Auto-sync from {source}",
                            timestamp=now,
                            is_sync=True,
                        )
                    except Exception as e:
                        errors.append(f"Auto-apply trade failed for {asset_code}: {e}")
            else:
                dup = False
                for pt in pending_trades:
                    if pt.asset_code == asset_code and pt.action == action:
                        if abs(pt.quantity - quantity) <= Decimal("0.0001"):
                            dup = True
                            break
                if not dup:
                    pending_id = uuid.uuid4().hex[:12]
                    pending = PendingTrade(
                        id=pending_id,
                        asset_code=asset_code,
                        asset_type=asset_type,
                        action=action,
                        quantity=quantity,
                        price=price,
                        date=now,
                        source=source,
                        status="pending",
                        created_at=now,
                    )
                    try:
                        self.storage.save_pending_trade(pending)
                        pending_count += 1
                        summary_parts.append(
                            f"{asset_code} için {action.value} onay bekliyor."
                        )
                    except Exception as e:
                        errors.append(f"Failed to save pending trade: {e}")

        for new_h in report.new_holdings:
            price = new_h.cost_basis
            handle_trade(
                new_h.asset_code,
                new_h.asset_type,
                TradeAction.BUY,
                new_h.quantity,
                price,
            )

        for qd in report.quantity_diffs:
            asset_code = qd["asset_code"]
            diff = qd["diff"]
            parsed_h = parsed_map.get(asset_code)
            local_h = local_map.get(asset_code)
            if parsed_h and local_h:
                if diff > 0:
                    price = parsed_h.cost_basis
                    handle_trade(
                        asset_code, parsed_h.asset_type, TradeAction.BUY, diff, price
                    )
                elif diff < 0:
                    price = local_h.cost_basis
                    handle_trade(
                        asset_code,
                        parsed_h.asset_type,
                        TradeAction.SELL,
                        abs(diff),
                        price,
                    )

        for closed_code in report.closed_holdings:
            local_h = local_map.get(closed_code)
            if local_h and closed_code != "YATIRIM":
                parsed_types = {h.asset_type for h in parsed.holdings}
                from src.core.models import AssetType

                is_gold_scanned = local_h.asset_type == AssetType.GOLD and (
                    parsed.bank_accounts
                    or parsed.cash_balance > 0
                    or "GLD" in [h.asset_code for h in parsed.holdings]
                )

                # Browser sync scans the entire "Fon Portföyüm" which includes all these types.
                # If one of these is missing, it means it was sold, even if its type is no longer in parsed_types.
                FUND_TYPES = {
                    AssetType.EQUITY,
                    AssetType.MONEY_MARKET,
                    AssetType.FOREIGN_EQUITY,
                    AssetType.FIXED_INCOME,
                    AssetType.TEFAS_FUND,
                    AssetType.IPO,
                }
                is_fund_scanned = (
                    source == "browser" and local_h.asset_type in FUND_TYPES
                )

                if (
                    local_h.asset_type in parsed_types
                    or is_gold_scanned
                    or is_fund_scanned
                ):
                    handle_trade(
                        closed_code,
                        local_h.asset_type,
                        TradeAction.SELL,
                        local_h.quantity,
                        local_h.cost_basis,
                    )

        # Update holdings quantity in local tracker
        if self.config.auto_apply_trades:
            for h in parsed.holdings:
                try:
                    self.tracker.sync_holding(
                        asset_code=h.asset_code,
                        asset_type=h.asset_type,
                        quantity=h.quantity,
                        cost_basis=h.cost_basis,
                    )
                    summary_parts.append(
                        f"{h.asset_code}: {h.quantity} adet eşitlendi."
                    )
                except Exception as e:
                    logger.warning(
                        f"Failed to sync holding via tracker for {h.asset_code}: {e}"
                    )

            # Delete holdings in local DB that are no longer in the statement (only if their asset_type matches the statement's category)
            if report.closed_holdings:
                parsed_types = {h.asset_type for h in parsed.holdings}
                for closed_code in report.closed_holdings:
                    try:
                        local_h = self.storage.get_holding(closed_code)
                        if closed_code == "YATIRIM" or (
                            local_h and local_h.asset_type in parsed_types
                        ):
                            self.storage.delete_holding(closed_code)
                            summary_parts.append(
                                f"{closed_code} (portföyde bulunmadığı için kaldırıldı)."
                            )
                    except Exception as e:
                        logger.warning(
                            f"Failed to delete closed holding {closed_code}: {e}"
                        )

        # Always purge dummy YATIRIM asset if real fund/stock holdings exist
        if any(h.asset_code not in ("GLD", "YATIRIM") for h in parsed.holdings):
            try:
                self.storage.delete_holding("YATIRIM")
            except Exception as _e:
                pass

        summary = (
            " ".join(summary_parts)
            if summary_parts
            else "Eşitleme tamamlandı. Değişiklik yok."
        )
        completed_at = datetime.now()

        sync_log = SyncLog(
            source=source,
            status="success" if not errors else "partial",
            started_at=started_at,
            completed_at=completed_at,
            summary=summary,
            error_detail="\n".join(errors) if errors else "",
        )
        try:
            self.storage.save_sync_log(sync_log)
        except Exception as e:
            logger.error(f"Failed saving sync log: {e}")

        return SyncResult(
            status="success" if not errors else "partial",
            timestamp=completed_at,
            report=report,
            errors=errors,
            pending_trades_created=pending_count,
        )
