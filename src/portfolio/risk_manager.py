from collections import defaultdict
from decimal import Decimal

from src.core.models import AssetType, MarketRegime, Order, TradeAction
from src.core.taxonomy import TaxonomyRegistry
from src.portfolio.models import PortfolioSummary
from typing import Optional


class RiskManager:
    """Evaluates proposed orders against portfolio constraints."""

    def __init__(
        self,
        max_asset_weight: float = 0.15,
        max_sector_weight: float = 0.30,
        regime_scale_factors: Optional[dict[MarketRegime, Decimal]] = None,
    ):
        self.max_asset_weight = max_asset_weight
        self.max_sector_weight = max_sector_weight
        self.regime_scale_factors = regime_scale_factors or {
            MarketRegime.BEAR: Decimal("0.50"),
            MarketRegime.NEUTRAL: Decimal("1.00"),
            MarketRegime.BULL: Decimal("1.00"),
        }

    def filter_orders(
        self,
        proposed_orders: list[Order],
        summary: PortfolioSummary,
        current_regime: MarketRegime = MarketRegime.NEUTRAL,
    ) -> list[Order]:
        """Downsize or reject orders that violate risk limits."""
        filtered_orders = []

        # Current weights simulation
        current_weights: dict[str, Decimal] = (
            {k: Decimal(str(v)) for k, v in summary.allocation.items()}
            if summary.allocation
            else {}
        )
        total_value = summary.total_value
        max_asset_weight = Decimal(str(self.max_asset_weight))
        max_sector_weight = Decimal(str(self.max_sector_weight))

        if total_value <= Decimal("0"):
            return proposed_orders

        # Build current sector weights from existing portfolio
        sector_weights: dict[AssetType, Decimal] = defaultdict(Decimal)
        for asset_code, weight in current_weights.items():
            asset_type = TaxonomyRegistry.classify(asset_code)
            sector_weights[asset_type] += weight

        for order in proposed_orders:
            if order.action == TradeAction.SELL:
                # Selling reduces risk, so we just allow it
                filtered_orders.append(order)
                continue

            # Apply regime scaling for BUY orders
            regime_scale = self.regime_scale_factors.get(current_regime, Decimal("1.0"))
            if order.action == TradeAction.BUY and regime_scale < Decimal("1.0"):
                order.amount *= regime_scale
                if "SCALED by Regime" not in order.reason:
                    order.reason += f" [SCALED by Regime: {regime_scale}]"

            # For BUY orders, check against max_asset_weight
            order_weight_pct = order.amount / total_value
            current_weight = current_weights.get(order.asset_code, Decimal("0"))

            projected_weight = current_weight + order_weight_pct

            if projected_weight > max_asset_weight:
                # Downsize the order to fit asset limit
                allowed_weight = max_asset_weight - current_weight
                if allowed_weight <= Decimal("0"):
                    order.reason += (
                        " [REJECTED by RiskManager: max_asset_weight exceeded]"
                    )
                    order.amount = Decimal("0")
                else:
                    order.reason += f" [DOWNSIZED by RiskManager: from {float(order_weight_pct) * 100:.1f}% to {float(allowed_weight) * 100:.1f}%]"
                    order.amount = total_value * allowed_weight
                    order_weight_pct = allowed_weight

            # Check against max_sector_weight
            if order.amount > Decimal("0"):
                asset_type = TaxonomyRegistry.classify(order.asset_code)
                current_sector = sector_weights.get(asset_type, Decimal("0"))
                projected_sector = current_sector + order_weight_pct

                if projected_sector > max_sector_weight:
                    sector_allowed = max_sector_weight - current_sector
                    if sector_allowed <= Decimal("0"):
                        order.reason += f" [REJECTED by RiskManager: max_sector_weight ({float(max_sector_weight) * 100:.0f}%) exceeded for {asset_type.name}]"
                        order.amount = Decimal("0")
                    else:
                        # Downsize to fit within sector limit
                        final_weight = min(order_weight_pct, sector_allowed)
                        if final_weight < order_weight_pct:
                            order.reason += f" [DOWNSIZED by RiskManager: sector {asset_type.name} capped at {float(max_sector_weight) * 100:.0f}%]"
                            order.amount = total_value * final_weight
                            order_weight_pct = final_weight

            if order.amount > Decimal("0"):
                filtered_orders.append(order)
                current_weights[order.asset_code] = current_weight + (
                    order.amount / total_value
                )
                asset_type = TaxonomyRegistry.classify(order.asset_code)
                sector_weights[asset_type] += order.amount / total_value

        return filtered_orders
