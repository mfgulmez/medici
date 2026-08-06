from datetime import datetime
from typing import List, Optional
from decimal import Decimal

from src.core.models import Order, TradeAction, ExecutionStatus, AssetType


class OrderExecutionSystem:
    """OEMS - Validates and processes orders before execution."""

    def __init__(self, tefas_cutoff_hour: int = 13, tefas_cutoff_minute: int = 30):
        self.tefas_cutoff_hour = tefas_cutoff_hour
        self.tefas_cutoff_minute = tefas_cutoff_minute

    def process_orders(
        self,
        orders: List[Order],
        daily_changes: dict[str, float],
        eval_time: Optional[datetime] = None,
    ) -> List[Order]:
        """Validate orders against execution constraints like Taban Lockup and TEFAS cutoff."""
        now = eval_time or datetime.now()
        current_minute_of_day = now.hour * 60 + now.minute
        cutoff_minute_of_day = self.tefas_cutoff_hour * 60 + self.tefas_cutoff_minute

        from src.core.taxonomy import TaxonomyRegistry

        for order in orders:
            # TEFAS cutoff filter (Funds have 3-letter codes)
            is_tefas = len(order.asset_code) == 3 and order.asset_code not in (
                "USD",
                "EUR",
                "GBP",
            )
            if (
                is_tefas
                and current_minute_of_day > cutoff_minute_of_day
                and order.action in [TradeAction.BUY, TradeAction.SELL]
            ):
                order.status = ExecutionStatus.QUEUED
                order.execution_notes = f"Past {self.tefas_cutoff_hour}:{self.tefas_cutoff_minute} cutoff. Queued for T+1 execution."
                continue

            # Check Taban Lockup (Limit down) for SELL orders
            if order.action == TradeAction.SELL:
                change = daily_changes.get(order.asset_code, 0.0)
                if change <= -0.095:
                    order.status = ExecutionStatus.REJECTED
                    order.execution_notes = f"HIGH RISK: Taban limit down detected ({change * 100:.2f}%). Sell execution blocked."
                    continue
                elif order.status == ExecutionStatus.PROPOSED:
                    order.status = ExecutionStatus.APPROVED

        return orders
