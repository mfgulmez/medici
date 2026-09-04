import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from src.core.models import ExecutionStatus, Order


@dataclass
class ValorEarmark:
    id: str
    sell_order_id: str
    ticker: str
    amount: Decimal
    trade_date: date
    value_date: date
    earmarked_for_buy_order_id: str | None = None
    is_settled: bool = False


class ValorClearingQueue:
    """Execution queue enforcing Non-Margin Clearing Invariance across multi-asset settlement timelines.

    Rules (ADR 0019):
    1. Cash receivables from trade date T with clearing lag N settle on T + N.
    2. Reinvestment purchases must satisfy T_settle_buy >= T_settle_sell.
    3. Prevents cash overdrafts and unauthorized margin interest drag in cash-account mandates.
    4. Earmarked cash is held exclusively for designated buy legs until settlement or cancellation.
    """

    def __init__(self, settled_cash: Decimal = Decimal("0")):
        self.settled_cash = settled_cash
        self._earmarks: dict[str, ValorEarmark] = {}

    def register_sale(
        self,
        sell_order_id: str,
        ticker: str,
        amount: Decimal,
        trade_date: date,
        clearing_days: int = 2,
    ) -> ValorEarmark:
        """Records expected cash receivables maturing on trade_date + clearing_days."""
        # Simple settlement date calculation (for calendar days/business days)
        val_date = trade_date + timedelta(days=clearing_days)
        earmark = ValorEarmark(
            id=str(uuid.uuid4()),
            sell_order_id=sell_order_id,
            ticker=ticker,
            amount=amount,
            trade_date=trade_date,
            value_date=val_date,
            earmarked_for_buy_order_id=None,
            is_settled=False,
        )
        self._earmarks[earmark.id] = earmark
        return earmark

    def get_earmark(self, earmark_id: str) -> ValorEarmark | None:
        return self._earmarks.get(earmark_id)

    def earmark_receivable(self, earmark_id: str, buy_order_id: str) -> bool:
        """Reserves an unsettled receivable for a specific buy order."""
        em = self._earmarks.get(earmark_id)
        if em and em.earmarked_for_buy_order_id is None:
            em.earmarked_for_buy_order_id = buy_order_id
            return True
        return False

    def release_earmark(self, buy_order_id: str) -> bool:
        """Releases all earmarks reserved for a given buy order."""
        released = False
        for em in self._earmarks.values():
            if em.earmarked_for_buy_order_id == buy_order_id:
                em.earmarked_for_buy_order_id = None
                released = True
        return released

    def can_fund_purchase(
        self,
        required_amount: Decimal,
        purchase_settlement_date: date,
    ) -> tuple[bool, list[str]]:
        """Validates that available settled cash + unreserved receivables maturing <= purchase_settlement_date cover required_amount."""
        available_funding = self.settled_cash
        reasons = [f"Settled Cash: {self.settled_cash} TL"]

        for em in self._earmarks.values():
            if em.is_settled or em.value_date <= purchase_settlement_date:
                if em.earmarked_for_buy_order_id is None:
                    available_funding += em.amount
                    reasons.append(
                        f"Receivable from {em.ticker} (maturing {em.value_date}): {em.amount} TL"
                    )

        if available_funding >= required_amount:
            return True, reasons

        return False, [
            f"Insufficient funds for settlement on {purchase_settlement_date}: required {required_amount} TL, available {available_funding} TL"
        ]

    def get_valor_timeline(
        self, as_of_date: date | None = None
    ) -> list[dict[str, Any]]:
        """Returns chronological breakdown of settled cash and upcoming receivables."""
        base_date = as_of_date or date.today()
        timeline = [
            {
                "date": base_date.isoformat(),
                "lag": "T+0",
                "settled_amount": float(self.settled_cash),
                "unsettled_receivables": 0.0,
                "tickers": [],
            }
        ]

        by_date: dict[date, dict[str, Any]] = {}
        for em in self._earmarks.values():
            if not em.is_settled and em.value_date >= base_date:
                if em.value_date not in by_date:
                    days_ahead = (em.value_date - base_date).days
                    by_date[em.value_date] = {
                        "date": em.value_date.isoformat(),
                        "lag": f"T+{days_ahead}",
                        "settled_amount": 0.0,
                        "unsettled_receivables": 0.0,
                        "tickers": [],
                    }
                by_date[em.value_date]["unsettled_receivables"] += float(em.amount)
                by_date[em.value_date]["tickers"].append(em.ticker)

        for d in sorted(by_date.keys()):
            timeline.append(by_date[d])

        return timeline


class DayOrderExpiryHandler:
    """Cancels unfilled residual limit quantities at market close (EOD), enforcing Day-Order Invariance."""

    @staticmethod
    def expire_unfilled_day_orders(orders: list[Order]) -> list[Order]:
        expired: list[Order] = []
        for o in orders:
            if o.status == ExecutionStatus.PENDING:
                o.status = ExecutionStatus.CANCELLED
                o.execution_notes = (
                    o.execution_notes + " | " if o.execution_notes else ""
                ) + "Day-Order Invariance: Unfilled balance expired at EOD"
                expired.append(o)
        return expired


class PartialFillStateMachine:
    """Manages signal state transitions upon order execution fills."""

    @staticmethod
    def process_partial_fill(
        signal_state: str,
        requested_qty: Decimal,
        filled_qty: Decimal,
    ) -> str:
        """Transitions signal to CONSUMED on partial fill, booking executed lots into portfolio."""
        if filled_qty > Decimal("0"):
            return "CONSUMED"
        return signal_state
