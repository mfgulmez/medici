import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Protocol

from src.core.exceptions import InsufficientFundsError, InvalidTradeError
from src.core.models import AssetType, Holding, Trade, TradeAction
from src.core.ports import StoragePort


class HoldingsReader(Protocol):
    """Read-only interface for retrieving portfolio holdings."""

    def get_holdings(self) -> list[Holding]: ...


from src.core.calendar import add_business_days as calendar_add_business_days


def _add_business_days(start_dt: datetime, num_days: int) -> str:
    res = calendar_add_business_days(start_dt, num_days)
    if isinstance(res, datetime):
        return res.date().isoformat()
    return res.isoformat()


from src.core.taxonomy import TaxonomyRegistry


class PortfolioTracker:
    """Manages holdings, trade history, and valör settlements."""

    def __init__(self, storage: StoragePort):
        self._storage = storage

    @property
    def cash_balance(self) -> Decimal:
        return self._storage.get_cash_balance()

    @cash_balance.setter
    def cash_balance(self, value: Decimal) -> None:
        self._storage.set_cash_balance(value)

    def process_pending_settlements(
        self, as_of_date: datetime | None = None
    ) -> list[dict[Any, Any]]:
        """Check and settle all pending settlements whose settlement date is on or before as_of_date."""
        target_date_str = (as_of_date or datetime.now(UTC)).date().isoformat()

        pending = self._storage.get_pending_settlements()
        settled_list = []
        for p in pending:
            if p["settlement_date"] <= target_date_str:
                amount = Decimal(str(p["amount"]))
                current_cash = self._storage.get_cash_balance()
                self._storage.set_cash_balance(current_cash + amount)
                self._storage.settle_pending_settlement(p["id"])
                settled_list.append(p)
        return settled_list

    def record_trade(
        self,
        asset_code: str,
        asset_type: AssetType,
        action: TradeAction,
        quantity: Decimal,
        price: Decimal,
        notes: str = "",
        timestamp: datetime | None = None,
        is_sync: bool = False,
    ) -> Trade:
        """Record a trade and update holdings accordingly.
        For BUY: increases holding quantity, updates cost basis (weighted average).
        For SELL: decreases holding quantity, cost basis stays per-unit. Applies Stopaj withholding tax.
        Valörlü İşlemler: If sell_valor_days > 0, cash proceeds are directed to pending_settlements.
        If is_sync is True, cash balance checks and cash/settlement modifications are skipped.
        """
        trade_time = timestamp or datetime.now(UTC)
        self.process_pending_settlements(trade_time)

        try:
            self._storage.deactivate_signals_for_asset(asset_code)
        except Exception as _e:
            pass

        trade = Trade(
            id=str(uuid.uuid4()),
            asset_code=asset_code,
            asset_type=asset_type,
            action=action,
            quantity=quantity,
            price=price,
            date=trade_time,
            notes=notes,
        )

        holding = self._storage.get_holding(asset_code)
        trade_cost = quantity * price

        if action == TradeAction.BUY:
            if not is_sync:
                # Check sufficient cash balance
                cash = self._storage.get_cash_balance()
                if cash < trade_cost:
                    raise InsufficientFundsError(
                        f"Yetersiz bakiye: ₺{trade_cost:.2f} gerekli, mevcut bakiye: ₺{cash:.2f}"
                    )

                # Deduct cash
                self._storage.set_cash_balance(cash - trade_cost)

            if holding:
                old_qty = holding.quantity
                old_cost_basis = holding.cost_basis
                new_qty = old_qty + quantity
                # Update cost basis using weighted average
                new_cost_basis = (
                    (old_cost_basis * old_qty) + (price * quantity)
                ) / new_qty
                holding.quantity = new_qty
                holding.cost_basis = new_cost_basis
                holding.purchase_date = trade_time
            else:
                holding = Holding(
                    asset_code=asset_code,
                    asset_type=asset_type,
                    quantity=quantity,
                    cost_basis=price,
                    purchase_date=trade_time,
                )
            self._storage.save_holding(holding)

        elif action == TradeAction.SELL:
            if holding:
                # Due to float/decimal math on the frontend when selling by AMOUNT,
                # a microscopic quantity might remain (e.g. 0.000003).
                # If the remaining is less than 0.0001, we consider it fully sold.
                if holding.quantity < quantity and (
                    holding.quantity - quantity
                ) < Decimal("-0.0001"):
                    if not is_sync:
                        raise InvalidTradeError(
                            f"Insufficient quantity to sell {quantity} of {asset_code}. Current holding: {holding.quantity}"
                        )

                if not is_sync:
                    taxonomy = TaxonomyRegistry.get_taxonomy(asset_type, asset_code)
                    sell_valor_days = taxonomy.valor_sell_days

                    # --- Stopaj (Withholding Tax) Calculation ---
                    capital_gain = (price - holding.cost_basis) * quantity
                    stopaj_amount = Decimal("0")
                    if capital_gain > Decimal("0") and taxonomy.stopaj_rate > Decimal(
                        "0"
                    ):
                        stopaj_amount = capital_gain * taxonomy.stopaj_rate

                    net_proceeds = trade_cost - stopaj_amount

                    if sell_valor_days > 0:
                        settlement_date = _add_business_days(
                            trade_time, sell_valor_days
                        )
                        self._storage.save_pending_settlement(
                            id=str(uuid.uuid4()),
                            trade_id=trade.id or "",
                            asset_code=asset_code,
                            action="SELL",
                            amount=net_proceeds,
                            settlement_date=settlement_date,
                        )
                    else:
                        # T+0 Immediate cash settlement
                        cash = self._storage.get_cash_balance()
                        self._storage.set_cash_balance(cash + net_proceeds)

                holding.quantity -= quantity
                holding.purchase_date = trade_time
                if holding.quantity <= Decimal("0.0001"):
                    self._storage.delete_holding(asset_code)
                else:
                    self._storage.save_holding(holding)
            else:
                if not is_sync:
                    raise ValueError(f"Cannot sell {asset_code}: Holding not found")

        self._storage.save_trade(trade)
        return trade

    def get_holdings(self) -> list[Holding]:
        """Get all current holdings."""
        return self._storage.get_holdings()

    def get_holding(self, asset_code: str) -> Holding | None:
        """Get a specific holding."""
        return self._storage.get_holding(asset_code)

    def get_trade_history(self) -> list[Trade]:
        """Get all trades."""
        return self._storage.get_trades()

    def sync_holding(
        self,
        asset_code: str,
        asset_type: AssetType,
        quantity: Decimal,
        cost_basis: Decimal = Decimal("0"),
    ) -> Holding | None:
        """
        Directly synchronizes a holding's quantity and cost basis from a bank statement or sync source.
        If quantity <= 0, deletes the holding.
        """
        if quantity <= Decimal("0.0001"):
            self._storage.delete_holding(asset_code)
            return None

        holding = self._storage.get_holding(asset_code)
        if holding:
            holding.quantity = quantity
            holding.asset_type = asset_type
            if cost_basis > Decimal("0"):
                holding.cost_basis = cost_basis
            holding.purchase_date = datetime.now(UTC)

        else:
            holding = Holding(
                asset_code=asset_code,
                asset_type=asset_type,
                quantity=quantity,
                cost_basis=cost_basis if cost_basis > Decimal("0") else Decimal("1.0"),
                purchase_date=datetime.now(UTC),
            )
        self._storage.save_holding(holding)
        return holding

    def apply_split(self, asset_code: str, factor: Decimal) -> bool:
        """
        Adjusts holding quantity and unit cost basis in response to a stock/fund split (ADR 0008).
        Maintains total invested capital invariance: Q_new = Q_old * factor, Cost_new = Cost_old / factor.
        """
        if factor <= Decimal("0"):
            raise ValueError(f"Invalid split factor: {factor}")

        holding = self._storage.get_holding(asset_code)
        if not holding or holding.quantity <= Decimal("0"):
            return False

        old_qty = holding.quantity
        old_cost = holding.cost_basis

        # Scale quantity and inverse-scale cost basis
        holding.quantity = (old_qty * factor).quantize(Decimal("0.000001"))
        holding.cost_basis = (old_cost / factor).quantize(Decimal("0.000001"))

        self._storage.save_holding(holding)
        return True
