from datetime import datetime
from decimal import Decimal

from src.core.models import AssetType, ExecutionStatus, MarketRegime, Order, TradeAction
from src.core.taxonomy import TaxonomyRegistry
from src.portfolio.models import PortfolioSummary
from src.portfolio.risk_manager import RiskManager


class OrderExecutionSystem:
    """OEMS - Validates and processes orders before execution, enforcing RiskManager and Taban Lockups."""

    def __init__(
        self,
        tefas_cutoff_hour: int = 13,
        tefas_cutoff_minute: int = 30,
        risk_manager: RiskManager | None = None,
    ):
        self.tefas_cutoff_hour = tefas_cutoff_hour
        self.tefas_cutoff_minute = tefas_cutoff_minute
        self.risk_manager = risk_manager or RiskManager()

    def process_orders(
        self,
        orders: list[Order],
        daily_changes: dict[str, float],
        eval_time: datetime | None = None,
        summary: PortfolioSummary | None = None,
        current_regime: MarketRegime = MarketRegime.NEUTRAL,
    ) -> list[Order]:
        """Validate orders against execution constraints like Taban Lockup, TEFAS cutoff, and RiskManager limits."""
        now = eval_time or datetime.now()
        current_minute_of_day = now.hour * 60 + now.minute
        cutoff_minute_of_day = self.tefas_cutoff_hour * 60 + self.tefas_cutoff_minute

        processed_orders = []

        for order in orders:
            # Check Taban Lockup (Limit down) for SELL orders
            if order.action == TradeAction.SELL:
                change = daily_changes.get(order.asset_code, 0.0)
                if change <= -0.095:
                    order.status = ExecutionStatus.REJECTED
                    order.execution_notes = (
                        f"HIGH RISK: Taban limit down detected ({change * 100:.2f}%). Sell execution blocked."
                    )
                    processed_orders.append(order)
                    continue

            # TEFAS cutoff filter using TaxonomyRegistry
            taxonomy = TaxonomyRegistry.get(order.asset_code)
            is_tefas = taxonomy.tefas_cutoff_time is not None or (
                len(order.asset_code) == 3 and order.asset_code not in ("USD", "EUR", "GBP")
            )

            if (
                is_tefas
                and current_minute_of_day > cutoff_minute_of_day
                and order.action in [TradeAction.BUY, TradeAction.SELL]
            ):
                order.status = ExecutionStatus.QUEUED
                order.execution_notes = (
                    f"Past {self.tefas_cutoff_hour}:{self.tefas_cutoff_minute:02d} cutoff. Queued for T+1 execution."
                )
                processed_orders.append(order)
                continue

            processed_orders.append(order)

        # Apply RiskManager filters for orders passing initial OEMS validation
        if summary is not None and self.risk_manager:
            valid_unrejected = [
                o for o in processed_orders if o.status != ExecutionStatus.REJECTED
            ]
            rejected = [
                o for o in processed_orders if o.status == ExecutionStatus.REJECTED
            ]
            filtered = self.risk_manager.filter_orders(
                valid_unrejected, summary, current_regime=current_regime
            )
            return rejected + filtered

        return processed_orders
