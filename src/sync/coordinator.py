import logging
import uuid
from datetime import datetime
from decimal import Decimal
from src.core.config import SyncConfig
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.portfolio.tracker import PortfolioTracker
from src.sync.email_parser import EmailStatementParser
from src.sync.reconciler import Reconciler
from src.sync.models import SyncResult, SyncLog, PendingTrade, ParsedPortfolio

logger = logging.getLogger(__name__)

class SyncCoordinator:
    """
    Orchestrates the email fetching, PDF parsing, reconciliation, and database synchronization.
    """
    def __init__(self, config: SyncConfig, storage: SQLiteAdapter, tracker: PortfolioTracker):
        self.config = config
        self.storage = storage
        self.tracker = tracker
        self.parser = EmailStatementParser(
            imap_host=config.imap_host,
            imap_port=config.imap_port,
            username=config.imap_username,
            password=config.imap_password
        )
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
                elif "hesap" in filename.lower() or "ekstre" in filename.lower() or "portfoy" in filename.lower():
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
            pending_trades = self.storage.get_pending_trades()
        except Exception as e:
            err_msg = f"Failed fetching local portfolio state: {str(e)}"
            errors.append(err_msg)
            return SyncResult(status="error", timestamp=started_at, report=None, errors=errors)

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
            pending_trades=pending_trades
        )

        summary_parts = []
        
        # Process unmatched trades (from email confirmation)
        if report.unmatched_trades:
            summary_parts.append(f"Found {len(report.unmatched_trades)} unmatched trades.")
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
                            timestamp=p_trade.date
                        )
                        logger.info(f"Auto-applied trade: {p_trade.action.value} {p_trade.quantity} {p_trade.asset_code}")
                    except Exception as e:
                        errors.append(f"Auto-apply trade failed for {p_trade.asset_code}: {e}")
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
                        created_at=datetime.now()
                    )
                    try:
                        self.storage.save_pending_trade(pending)
                    except Exception as e:
                        errors.append(f"Failed to save pending trade: {e}")

        # Update cash balance if we parsed a new cash statement and config allows or difference exists
        if latest_portfolio and abs(report.cash_diff) > Decimal('0.01'):
            if self.config.auto_apply_trades:
                try:
                    self.storage.set_cash_balance(parsed_cash)
                    summary_parts.append(f"Updated cash balance to {parsed_cash} TL (Diff: {report.cash_diff:+}).")
                except Exception as e:
                    errors.append(f"Failed to update cash balance: {e}")
            else:
                summary_parts.append(f"Cash mismatch detected: {report.cash_diff:+} TL.")

        # Log portfolio drift stats
        if report.quantity_diffs:
            summary_parts.append(f"Detected quantity differences in {len(report.quantity_diffs)} assets.")
        if report.new_holdings:
            summary_parts.append(f"New positions found: {', '.join([h.asset_code for h in report.new_holdings])}.")

        summary = " ".join(summary_parts) if summary_parts else "Sync completed. No changes detected."
        status = "error" if errors and not summary_parts else ("partial" if errors else "success")
        
        # Save Sync Log to DB
        completed_at = datetime.now()
        sync_log = SyncLog(
            source="email",
            status=status,
            started_at=started_at,
            completed_at=completed_at,
            summary=summary,
            error_detail="\n".join(errors) if errors else ""
        )
        try:
            self.storage.save_sync_log(sync_log)
        except Exception as e:
            logger.error(f"Failed saving sync log: {e}")

        return SyncResult(status=status, timestamp=completed_at, report=report, errors=errors)

    def run_browser_sync(self) -> SyncResult:
        """
        Deferred browser sync trigger. Returns dummy result for now.
        """
        return SyncResult(
            status="error",
            timestamp=datetime.now(),
            report=None,
            errors=["Browser sync (Phase 2) is deferred and not yet implemented."]
        )
