import logging
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from src.backtest.data_loader import HistoricalDataLoader
from src.core.models import AssetType, Trade, TradeAction
from src.market.service import MarketDataService
from src.portfolio.tracker import PortfolioTracker

logger = logging.getLogger(__name__)

import typing
from typing import Any

from src.core.models import PricePoint
from src.core.ports import MarketDataPort, StoragePort
from src.core.taxonomy import TaxonomyRegistry


class MockStorage(StoragePort):
    def __init__(self) -> None:
        self.holdings: list[Any] = []
        self.signals: list[Any] = []
        self.pending_trades: list[Any] = []
        self.pending_settlements: list[dict[str, Any]] = []
        self.cash_balance: Decimal = Decimal("0")

    def get_holdings(self) -> list[Any]:
        return self.holdings

    def save_holding(self, holding: Any) -> None:
        for h in self.holdings:
            if h.asset_code == holding.asset_code:
                h.quantity = holding.quantity
                if hasattr(holding, "cost_basis"):
                    h.cost_basis = holding.cost_basis
                if hasattr(holding, "asset_type"):
                    h.asset_type = holding.asset_type
                if hasattr(holding, "purchase_date"):
                    h.purchase_date = holding.purchase_date
                return
        self.holdings.append(holding)

    def delete_holding(self, asset_code: str) -> None:
        self.holdings = [h for h in self.holdings if h.asset_code != asset_code]

    def get_holding(self, asset_code: str) -> Any | None:
        for h in self.holdings:
            if h.asset_code == asset_code:
                return h
        return None

    def get_cash_balance(self) -> Decimal:
        return self.cash_balance

    def set_cash_balance(self, value: Decimal) -> None:
        self.cash_balance = value

    def save_signal(self, signal: Any) -> None:
        self.signals.append(signal)

    def get_latest_signal_date(self, asset_code: str, action: Any) -> datetime | None:
        if not self.signals:
            return None
        relevant = [
            s for s in self.signals if s.asset_code == asset_code and s.action == action
        ]
        if not relevant:
            return None
        max_date = max(s.created_at for s in relevant)
        if isinstance(max_date, str):
            return datetime.fromisoformat(max_date)
        from typing import cast

        return cast(datetime, max_date)

    def get_pending_cash(self) -> Decimal:
        total = Decimal("0")
        for ps in self.pending_settlements:
            amount = ps.get("amount", Decimal("0"))
            if isinstance(amount, (int, float, str)):
                total += Decimal(str(amount))
            elif isinstance(amount, Decimal):
                total += amount
        return total

    def save_trade(self, trade: Any) -> None:
        pass

    def get_trades(self, limit: int | None = None) -> list[Any]:
        return []

    def save_pending_trade(self, trade: Any) -> None:
        self.pending_trades.append(trade)

    def get_pending_trades(self, include_rejected: bool = False) -> list[Any]:
        return [
            t
            for t in self.pending_trades
            if getattr(t, "status", "pending") == "pending"
        ]

    def update_pending_trade_status(self, trade_id: str, status: str) -> None:
        for t in self.pending_trades:
            if getattr(t, "id", None) == trade_id:
                t.status = status

    def save_price_snapshot(self, snapshot: Any) -> None:
        pass

    def get_price_history(self, asset_code: str, start: Any, end: Any) -> list[Any]:
        return []

    def get_latest_price(self, asset_code: str) -> Decimal | None:
        return None

    def get_latest_prices(self, asset_codes: list[str]) -> dict[str, Decimal]:
        return {}

    def get_signals(self, active_only: bool = True) -> list[Any]:
        if active_only:
            return [s for s in self.signals if getattr(s, "is_active", True)]
        return self.signals

    def get_signal(self, signal_id: str) -> Any | None:
        for s in self.signals:
            if getattr(s, "id", None) == signal_id:
                return s
        return None

    def delete_signal(self, signal_id: str) -> None:
        self.signals = [s for s in self.signals if getattr(s, "id", None) != signal_id]

    def deactivate_signals_for_asset(self, asset_code: str) -> None:
        for s in self.signals:
            if getattr(s, "asset_code", None) == asset_code:
                if hasattr(s, "is_active"):
                    s.is_active = False

    def save_portfolio_snapshot(self, snapshot: Any) -> None:
        pass

    def get_portfolio_snapshots(self, start: Any = None, end: Any = None) -> list[Any]:
        return []

    def save_kap_disclosure(self, disc: Any) -> None:
        pass

    def get_kap_disclosures(self, limit: int = 50) -> list[Any]:
        return []

    def get_last_disclosure_index(self) -> int:
        return 0

    def has_kap_disclosure(self, disclosure_index: int) -> bool:
        return False

    def save_pending_settlement(
        self,
        id: str,
        trade_id: str,
        asset_code: str,
        action: str,
        amount: Any,
        settlement_date: str,
    ) -> None:
        self.pending_settlements.append(
            {
                "id": id,
                "trade_id": trade_id,
                "asset_code": asset_code,
                "action": action,
                "amount": amount,
                "settlement_date": settlement_date,
            }
        )

    def get_pending_settlements(self) -> list[Any]:
        return self.pending_settlements

    def delete_pending_settlement(self, settlement_id: str) -> None:
        self.pending_settlements = [
            ps for ps in self.pending_settlements if ps["id"] != settlement_id
        ]

    def settle_pending_settlement(self, id: str) -> None:
        self.delete_pending_settlement(id)

    def save_sync_log(self, log: Any) -> None:
        pass

    def get_sync_logs(self, limit: int = 50) -> list[Any]:
        return []

    def create_user(self, user: Any) -> Any:
        return user

    def get_user_by_id(self, user_id: str) -> Any | None:
        return None

    def get_user_by_email(self, email: str) -> Any | None:
        return None

    def update_user_subscription(
        self,
        user_id: str,
        tier: Any,
        status: Any,
        trial_ends_at: Any = None,
        current_period_ends_at: Any = None,
    ) -> bool:
        return True

    def get_daily_quota_count(
        self, user_id: str, quota_key: str, usage_date: str
    ) -> int:
        return 0

    def increment_daily_quota(
        self, user_id: str, quota_key: str, usage_date: str, amount: int = 1
    ) -> int:
        return amount

    def save_anomalies(self, records: list[Any]) -> None:
        if not hasattr(self, "anomalies"):
            self.anomalies = []
        self.anomalies.extend(records)

    def get_anomalies(
        self, asset_code: str | None = None, limit: int = 100
    ) -> list[Any]:
        if not hasattr(self, "anomalies"):
            self.anomalies = []
        if asset_code:
            return [a for a in self.anomalies if a.asset_code == asset_code][:limit]
        return self.anomalies[:limit]



class MockMarketService(MarketDataService, MarketDataPort):
    """
    A time-machine market service that returns data as of a simulated date.
    """

    def get_exchange_rate_history(
        self, currency: str, start: typing.Any, end: typing.Any
    ) -> list[typing.Any]:
        return []

    def get_gold_history(self, start: typing.Any, end: typing.Any) -> list[typing.Any]:
        return []

    def get_stock_history(
        self, symbol: str, start: typing.Any, end: typing.Any
    ) -> list[typing.Any]:
        return []

    def get_all_exchange_rates(self, date: typing.Any = None) -> dict[str, Decimal]:
        return {}

    def get_all_fund_prices(self, date: typing.Any = None) -> dict[str, Decimal]:
        return {}

    _xml_cache: typing.Any = None

    def __init__(self, data_loader: HistoricalDataLoader):
        self.data_loader = data_loader
        self.current_date: date = date.today()
        self.tefas = None
        self.tcmb = None
        self.gold = None
        self.ipo = None
        self.bist = None

    def set_date(self, new_date: date) -> None:
        self.current_date = new_date

    def get_latest_price(self, asset_code: str) -> Decimal:
        price = self.data_loader.get_price(asset_code, self.current_date)
        if price is None:
            return Decimal("0.0")
        return price

    def get_stock_price(self, symbol: str) -> Decimal:
        return self.get_latest_price(symbol)

    def get_fund_price(self, fund_code: str, date: Any = None) -> Decimal:
        return self.get_latest_price(fund_code)

    def get_gold_price(self) -> Decimal:
        return self.get_latest_price("GLD")

    def get_exchange_rate(self, currency: str) -> Decimal:
        return self.get_latest_price(currency)

    def get_policy_rate(self) -> Decimal:
        return Decimal("37.00")

    def get_active_ipos(self) -> list[dict[typing.Any, typing.Any]]:
        return []

    def get_ipo_price(self, asset_code: str) -> Decimal:
        return self.get_latest_price(asset_code)

    def get_stock_details(self, symbol: str) -> dict[typing.Any, typing.Any]:
        return {}

    def get_price_history(self, asset_code: str, limit: int = 30) -> list[PricePoint]:
        history: list[PricePoint] = []
        # Go backwards from current_date up to limit days
        for i in range(limit - 1, -1, -1):
            d = self.current_date - timedelta(days=i)
            # Explicit look-ahead guard: never return data after current_date
            if d > self.current_date:
                continue
            if hasattr(self.data_loader, "get_adjusted_price"):
                p = self.data_loader.get_adjusted_price(asset_code, d, relative_to=self.current_date)
            else:
                p = self.data_loader.get_price(asset_code, d)
            if p is not None:
                history.append(PricePoint(date=d, price=p, high=p, low=p))
        return history

    def get_fund_history(
        self, fund_code: str, start_date: date, end_date: date, kind: str | None = None
    ) -> list[PricePoint]:
        # Implement enough for the interface
        return self.get_price_history(fund_code, 30)

    def fetch_market_data(
        self, asset_code: str, start_date: str
    ) -> dict[typing.Any, typing.Any]:
        return {}


def _classify_asset(asset_code: str, asset_type: AssetType | None = None) -> AssetType:
    """Classify an asset code to its correct AssetType."""
    if asset_type is not None:
        return asset_type
    from src.core.taxonomy import TaxonomyRegistry

    return TaxonomyRegistry.classify(asset_code)


def _is_tefas_fund(asset_code: str, asset_type: AssetType | None = None) -> bool:
    """Check if an asset is a TEFAS fund (NAV-based, no slippage/commission)."""
    clean_code = asset_code.split(":")[1] if ":" in asset_code else asset_code
    actual_type = _classify_asset(clean_code, asset_type)
    if actual_type in (
        AssetType.TEFAS_FUND,
        AssetType.BES_FUND,
        AssetType.MONEY_MARKET,
        AssetType.FIXED_INCOME,
        AssetType.FOREIGN_EQUITY,
    ):
        return True
    return len(clean_code) == 3 and clean_code != "GLD"


from src.core.calendar import add_business_days as _calendar_add_business_days


def _add_business_days(start_date: date, days: int) -> date:
    """Add N business days to a date, skipping weekends and TR holidays."""
    res = _calendar_add_business_days(start_date, days)
    if isinstance(res, datetime):
        return res.date()
    return res


class MockOEMS:
    """
    Simulates executing trades without sending real API requests.
    Directly updates the PortfolioTracker with slippage, commissions,
    valör settlement delays, and stopaj (withholding tax) applied.
    """

    def __init__(
        self, tracker: PortfolioTracker, market: MockMarketService, config: Any
    ):
        self.tracker = tracker
        self.market = market
        self.config = config
        self.bist_slippage = config.bist_slippage_pct
        self.bist_comm = config.bist_commission_pct
        self.tefas_comm = config.tefas_commission_pct
        self.dynamic_slippage = True
        self.reference_daily_volume = 1_000_000

        self.simulate_valor = getattr(config, "simulate_valor", True)
        self.simulate_stopaj = getattr(config, "simulate_stopaj", True)
        self.executed_trades: list[Trade] = []
        self.trade_records: list[Any] = []

        # Pending settlements: list of (settlement_date, amount)
        self.pending_settlements: list[dict[typing.Any, typing.Any]] = []
        # Pending orders for limit/stop execution
        self.pending_orders: list[dict[typing.Any, typing.Any]] = []

    def process_settlements(self, current_date: date) -> None:
        """Credit cash from settled trades."""
        settled = []
        for ps in self.pending_settlements:
            if current_date >= ps["settlement_date"]:
                self.tracker.cash_balance += ps["amount"]
                settled.append(ps)
                logger.debug(
                    f"[BACKTEST] Settlement credited: {ps['amount']:.2f} TL "
                    f"from {ps['asset_code']} sale on {ps['trade_date']}"
                )
        for s in settled:
            self.pending_settlements.remove(s)

    def process_pending_orders(self) -> None:
        """Check pending limit/stop orders against current prices and execute if triggered."""
        triggered = []
        for order in self.pending_orders:
            base_price = self.market.get_latest_price(order["asset_code"])
            if base_price <= Decimal("0"):
                continue

            trigger = False
            if order["order_type"] == "MARKET":
                trigger = True
            elif order["order_type"] == "LIMIT":
                if (
                    order["action"] == TradeAction.BUY
                    and base_price <= order["limit_price"]
                ):
                    trigger = True
                elif (
                    order["action"] == TradeAction.SELL
                    and base_price >= order["limit_price"]
                ):
                    trigger = True
            elif order["order_type"] in ("STOP", "TRAILING_STOP"):
                if (
                    order["action"] == TradeAction.BUY
                    and base_price >= order["stop_price"]
                ):
                    trigger = True
                elif (
                    order["action"] == TradeAction.SELL
                    and base_price <= order["stop_price"]
                ):
                    trigger = True

            if trigger:
                triggered.append(order)

        for order in triggered:
            self.pending_orders.remove(order)
            self.execute_trade(
                asset_code=order["asset_code"],
                asset_type=order["asset_type"],
                action=order["action"],
                quantity=order["quantity"],
                order_type="MARKET",  # Execute as market now that it's triggered
            )

    def execute_trade(
        self,
        asset_code: str,
        asset_type: AssetType,
        action: TradeAction,
        quantity: Decimal,
        order_type: str = "MARKET",
        limit_price: Decimal | None = None,
        stop_price: Decimal | None = None,
    ) -> Trade | None:
        """Execute a simulated trade with realistic cost modeling or queue if limit/stop."""
        if order_type != "MARKET":
            self.pending_orders.append(
                {
                    "asset_code": asset_code,
                    "asset_type": asset_type,
                    "action": action,
                    "quantity": quantity,
                    "order_type": order_type,
                    "limit_price": limit_price,
                    "stop_price": stop_price,
                    "status": "QUEUED",
                }
            )
            logger.debug(
                f"[BACKTEST] Queued {order_type} {action.name} order for {quantity} {asset_code}"
            )
            return None

        from src.backtest.models import TradeRecord

        base_price = self.market.get_latest_price(asset_code)
        actual_asset_type = _classify_asset(asset_code, asset_type)
        is_tefas = _is_tefas_fund(asset_code, actual_asset_type)

        # Enforce discrete integer lot sizing and dust sweep for BIST equities (1 lot = 1 share)
        if actual_asset_type == AssetType.EQUITY:
            if action == TradeAction.SELL:
                existing_h = self.tracker.get_holding(asset_code)
                if existing_h:
                    rem_raw = existing_h.quantity - quantity
                    if rem_raw > Decimal("0") and (rem_raw < Decimal("1.0") or (rem_raw * base_price) < Decimal("100.0")):
                        quantity = existing_h.quantity
                    else:
                        quantity = Decimal(int(quantity))
                else:
                    quantity = Decimal(int(quantity))
            else:
                quantity = Decimal(int(quantity))

            if quantity < Decimal("1.0"):
                logger.debug(
                    f"[BACKTEST] Trade rejected for {asset_code}: quantity {quantity} < 1 integer lot"
                )
                return None

        # Taban limit down check for SELL orders (-9.90%)
        if action == TradeAction.SELL and not is_tefas:
            prev_price = self.market.data_loader.get_price(
                asset_code, self.market.current_date - timedelta(days=1)
            )
            if prev_price and prev_price > Decimal("0"):
                change = float((base_price - prev_price) / prev_price)
                if change <= -0.099:
                    logger.warning(
                        f"[BACKTEST] SELL execution blocked for {asset_code}: Taban limit down ({change * 100:.2f}%)"
                    )
                    return None

        # --- Slippage ---
        # TEFAS funds: NAV-based execution, no slippage
        # BIST equities: market-order slippage applies
        if is_tefas:
            exec_price = base_price
            slippage_amount = Decimal("0")
        else:
            # Dynamic slippage: scale with order size if volume data available
            effective_slippage = self.bist_slippage
            if hasattr(self, "dynamic_slippage") and self.dynamic_slippage:
                # sqrt(order_value / reference_volume) scaling
                order_value = float(base_price * quantity)
                ref_volume = self.market.data_loader.get_volume(
                    asset_code, self.market.current_date
                )
                if not ref_volume or ref_volume <= 0:
                    ref_volume = getattr(self, "reference_daily_volume", 1_000_000)

                if ref_volume > 0:
                    impact_factor = min(3.0, (order_value / ref_volume) ** 0.5)
                    effective_slippage = self.bist_slippage * Decimal(
                        str(max(1.0, impact_factor))
                    )

            if action == TradeAction.BUY:
                exec_price = base_price * (Decimal("1.0") + effective_slippage)
            else:
                exec_price = base_price * (Decimal("1.0") - effective_slippage)
            slippage_amount = abs(exec_price - base_price) * quantity

        # --- Commission ---
        # TEFAS: 0% commission
        # BIST: configurable commission
        if is_tefas:
            comm_pct = self.tefas_comm
        else:
            comm_pct = self.bist_comm

        gross_value = exec_price * quantity
        commission = gross_value * comm_pct

        trade = Trade(
            id=str(uuid.uuid4()),
            asset_code=asset_code,
            asset_type=actual_asset_type,
            action=action,
            quantity=quantity,
            price=exec_price,
            date=datetime.combine(self.market.current_date, datetime.min.time()),
            notes=f"commission={commission}, slippage={slippage_amount}",
        )

        if action == TradeAction.BUY:
            total_cost = gross_value + commission
            if self.tracker.cash_balance >= total_cost or getattr(
                self.config, "allow_margin", False
            ):
                self.tracker.cash_balance -= total_cost
                # Update holding
                existing = None
                for h in self.tracker._storage.get_holdings():
                    if h.asset_code == asset_code:
                        existing = h
                        break
                if existing:
                    new_qty = existing.quantity + quantity
                    new_cost = (
                        (existing.cost_basis * existing.quantity)
                        + (exec_price * quantity)
                    ) / new_qty
                    existing.quantity = new_qty
                    existing.cost_basis = new_cost
                else:
                    from src.core.models import Holding

                    self.tracker._storage.save_holding(
                        Holding(
                            asset_code=asset_code,
                            asset_type=actual_asset_type,
                            quantity=quantity,
                            cost_basis=exec_price,
                            purchase_date=datetime.now(UTC),
                        )
                    )
                self.executed_trades.append(trade)
                self.trade_records.append(
                    TradeRecord(
                        asset_code=asset_code,
                        action=action.value
                        if hasattr(action, "value")
                        else str(action),
                        quantity=quantity,
                        execution_price=exec_price,
                        base_price=base_price,
                        slippage=slippage_amount,
                        commission=commission,
                        stopaj=Decimal("0"),
                        net_proceeds=-(gross_value + commission),
                        trade_date=self.market.current_date.strftime("%Y-%m-%d"),
                        settlement_date=self.market.current_date.strftime("%Y-%m-%d"),
                        pnl=None,
                    )
                )
                logger.debug(
                    f"[BACKTEST] BUY {quantity} {asset_code} @ {exec_price} (comm={commission})"
                )
            else:
                if self.pending_settlements and order_type == "MARKET":
                    self.pending_orders.append(
                        {
                            "asset_code": asset_code,
                            "asset_type": actual_asset_type,
                            "action": action,
                            "quantity": quantity,
                            "order_type": "MARKET",
                            "status": "AWAITING_CASH",
                        }
                    )
                    logger.debug(
                        f"[BACKTEST] Queued BUY {quantity} {asset_code} order awaiting settlement cash."
                    )
                else:
                    logger.warning(
                        f"[BACKTEST] Insufficient cash for {asset_code}. "
                        f"Needed {total_cost}, have {self.tracker.cash_balance}"
                    )
        else:
            # SELL
            existing = None
            for h in self.tracker.get_holdings():
                if h.asset_code == asset_code:
                    existing = h
                    break

            if existing and existing.quantity > Decimal("0"):
                sell_qty = min(quantity, existing.quantity)
                rem_qty = existing.quantity - sell_qty
                if rem_qty > Decimal("0"):
                    rem_val = rem_qty * base_price
                    # If remaining holding value < 100 TL or < 1 share for equities, sweep 100%
                    if rem_val < Decimal("100.0") or (actual_asset_type == AssetType.EQUITY and rem_qty < Decimal("1.0")):
                        sell_qty = existing.quantity

                gross_val = exec_price * sell_qty
                comm = gross_val * comm_pct
                net_proceeds = gross_val - comm
                capital_gain = (exec_price - existing.cost_basis) * sell_qty

                # --- Stopaj (Withholding Tax) ---
                stopaj_amount = Decimal("0")
                if self.simulate_stopaj and capital_gain > Decimal("0"):
                    taxonomy = TaxonomyRegistry.get_taxonomy(
                        actual_asset_type, asset_code
                    )
                    stopaj_rate = taxonomy.stopaj_rate
                    stopaj_amount = capital_gain * stopaj_rate
                    net_proceeds -= stopaj_amount

                # --- Valör (Settlement Delay) ---
                settlement_date = self.market.current_date
                if self.simulate_valor:
                    taxonomy = TaxonomyRegistry.get_taxonomy(
                        actual_asset_type, asset_code
                    )
                    valor_days = taxonomy.valor_sell_days
                    if valor_days > 0:
                        settlement_date = _add_business_days(
                            self.market.current_date, valor_days
                        )
                        self.pending_settlements.append(
                            {
                                "settlement_date": settlement_date,
                                "amount": net_proceeds,
                                "asset_code": asset_code,
                                "trade_date": self.market.current_date,
                            }
                        )
                        logger.debug(
                            f"[BACKTEST] SELL {sell_qty} {asset_code} @ {exec_price} "
                            f"(comm={comm}, stopaj={stopaj_amount}, "
                            f"settlement T+{valor_days} on {settlement_date})"
                        )
                    else:
                        # T+0 settlement: immediate cash credit
                        self.tracker.cash_balance += net_proceeds
                        logger.debug(
                            f"[BACKTEST] SELL {sell_qty} {asset_code} @ {exec_price} "
                            f"(comm={comm}, stopaj={stopaj_amount}, T+0)"
                        )
                else:
                    # No valör simulation: immediate credit
                    self.tracker.cash_balance += net_proceeds
                    logger.debug(
                        f"[BACKTEST] SELL {sell_qty} {asset_code} @ {exec_price} "
                        f"(comm={comm}, stopaj={stopaj_amount})"
                    )

                existing.quantity -= sell_qty
                if existing.quantity <= Decimal("1e-8"):
                    self.tracker._storage.delete_holding(asset_code)

                trade.quantity = sell_qty
                trade.notes = (
                    f"commission={comm}, slippage={slippage_amount}, "
                    f"stopaj={stopaj_amount}, net={net_proceeds}"
                )
                self.executed_trades.append(trade)
                net_pnl = capital_gain - comm - stopaj_amount
                cost_basis_total = existing.cost_basis * sell_qty
                pnl_pct = (
                    (net_pnl / cost_basis_total) * Decimal("100")
                    if cost_basis_total > Decimal("0")
                    else Decimal("0")
                )
                self.trade_records.append(
                    TradeRecord(
                        asset_code=asset_code,
                        action=action.value
                        if hasattr(action, "value")
                        else str(action),
                        quantity=sell_qty,
                        execution_price=exec_price,
                        base_price=base_price,
                        slippage=slippage_amount,
                        commission=comm,
                        stopaj=stopaj_amount,
                        net_proceeds=net_proceeds,
                        trade_date=self.market.current_date.strftime("%Y-%m-%d"),
                        settlement_date=settlement_date.strftime("%Y-%m-%d"),
                        pnl=net_pnl,
                        pnl_pct=pnl_pct,
                    )
                )

        return trade
