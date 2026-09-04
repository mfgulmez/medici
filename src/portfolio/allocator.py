import uuid
from decimal import Decimal
from typing import Any

from src.core.models import (
    AssetType,
    ExecutionStatus,
    ModelPortfolio,
    Order,
    PricePoint,
    Signal,
    TradeAction,
)
from src.portfolio.covariance import (
    correlation_penalty,
    inverse_volatility_weights,
    rolling_covariance,
)
from src.portfolio.models import PortfolioSummary
from src.signals.indicators import TechnicalIndicators
from src.signals.models import SignalContext


class PortfolioAllocator:
    """Allocates capital to signals based on Confidence-Based Risk Parity."""

    def __init__(
        self,
        base_allocation_pct: float = 0.05,
        min_allocation_pct: float = 0.01,
        atr_period: int = 14,
        min_order_amount_tl: float = 500.0,
        use_kelly: bool = False,
        use_inverse_vol_weighting: bool = False,
        correlation_threshold: float = 0.7,
        baseline_volatility: float = 0.02,
    ):
        self.base_allocation_pct = base_allocation_pct
        self.min_allocation_pct = min_allocation_pct
        self.atr_period = atr_period
        self.min_order_amount_tl = Decimal(str(min_order_amount_tl))
        self.use_kelly = use_kelly
        self.use_inverse_vol_weighting = use_inverse_vol_weighting
        self.correlation_threshold = correlation_threshold
        self.baseline_volatility = baseline_volatility

    def _kelly_fraction(self, signal: Signal, ctx_prices: list[PricePoint]) -> float:
        """Calculate Kelly fraction from recent 30-day price history."""
        if len(ctx_prices) < 31:
            return 0.05

        recent = ctx_prices[-31:]
        wins = []
        losses = []
        for i in range(1, len(recent)):
            prev = float(recent[i - 1].price)
            curr = float(recent[i].price)
            if prev <= 0:
                continue
            ret = (curr - prev) / prev
            if ret > 0:
                wins.append(ret)
            elif ret < 0:
                losses.append(abs(ret))

        if not wins and not losses:
            return 0.05

        win_rate = len(wins) / (len(wins) + len(losses))
        avg_win = sum(wins) / len(wins) if wins else 0.0
        avg_loss = sum(losses) / len(losses) if losses else 0.0

        if avg_loss == 0 or avg_win == 0:
            return 0.05

        avg_win_ratio = avg_win / avg_loss
        f_star = (win_rate * avg_win_ratio - (1.0 - win_rate)) / avg_win_ratio
        half_kelly = f_star / 2.0

        if half_kelly <= 0:
            return 0.0

        return max(0.01, min(0.10, half_kelly))

    def allocate(
        self,
        signals: list[Signal],
        summary: PortfolioSummary,
        contexts: dict[str, SignalContext],
    ) -> list[Order]:
        """Convert Signals to Orders with specific monetary amounts."""
        orders: list[Order] = []
        total_value = summary.total_value

        if total_value <= Decimal("0"):
            return orders

        # Pre-compute portfolio covariance including active signals and existing portfolio holdings
        correlations = {}
        if self.correlation_threshold < 1.0 or self.use_inverse_vol_weighting:
            histories = {
                code: [p.price for p in ctx.price_history]
                for code, ctx in contexts.items()
                if ctx and ctx.price_history
            }
            cov_data = rolling_covariance(histories, window=60)
            if cov_data:
                correlations = cov_data.get("correlation", {})
                if self.use_inverse_vol_weighting:
                    volatilities = cov_data.get("volatilities", {})
                    inv_weights = inverse_volatility_weights(volatilities)

        existing_codes = [
            h.asset_code for h in summary.holdings if h.current_value > Decimal("0")
        ]

        buy_orders_temp = []
        buy_assets_volatilities: dict[str, float] = {}

        for sig in signals:
            ctx = contexts.get(sig.asset_code) if contexts else None

            if sig.action == TradeAction.BUY:
                if not ctx or not ctx.price_history:
                    continue
                if self.use_kelly:
                    target_budget_pct = self._kelly_fraction(sig, ctx.price_history)
                else:
                    # Base budget based on confidence (Confidence 100 = base_allocation_pct)
                    confidence_ratio = float(sig.confidence) / 100.0
                    target_budget_pct = self.base_allocation_pct * confidence_ratio

                if target_budget_pct <= 0.0:
                    continue

                # Apply Risk Parity: Higher volatility (ATR as % of price) -> lower allocation
                prices = [p.price for p in ctx.price_history]
                highs = [
                    p.high if p.high is not None else p.price for p in ctx.price_history
                ]
                lows = [
                    p.low if p.low is not None else p.price for p in ctx.price_history
                ]

                if hasattr(ctx, "get_cached_indicator"):
                    atr_val = ctx.get_cached_indicator(
                        f"atr_{self.atr_period}",
                        lambda: TechnicalIndicators.atr(
                            prices, highs, lows, period=self.atr_period
                        ),
                    )
                else:
                    atr_val = TechnicalIndicators.atr(
                        prices, highs, lows, period=self.atr_period
                    )
                current_price = float(ctx.current_price)

                if atr_val and current_price > 0:
                    volatility_pct = atr_val / current_price
                    if volatility_pct > 0:
                        risk_multiplier = self.baseline_volatility / volatility_pct
                        target_budget_pct *= risk_multiplier

                # Apply correlation penalty against existing holdings
                penalty = correlation_penalty(
                    sig.asset_code,
                    existing_codes,
                    correlations,
                    self.correlation_threshold,
                )
                target_budget_pct *= penalty

                # Cap the budget
                target_budget_pct = max(
                    self.min_allocation_pct,
                    min(
                        target_budget_pct,
                        0.20 if self.use_kelly else self.base_allocation_pct,
                    ),
                )

                amount = total_value * Decimal(str(target_budget_pct))
                buy_orders_temp.append((sig, amount, target_budget_pct))

            elif sig.action == TradeAction.SELL:
                # Determine how much to sell based on current holdings
                holding = next(
                    (h for h in summary.holdings if h.asset_code == sig.asset_code),
                    None,
                )
                if not holding or holding.current_value <= Decimal("0"):
                    continue

                sell_ratio = Decimal("1.0")
                if hasattr(sig, "quantity_ratio") and sig.quantity_ratio is not None:
                    sell_ratio = Decimal(str(sig.quantity_ratio))
                elif sig.signal_type.name == "PROFIT_TAKE":
                    sell_ratio = Decimal("0.50")

                amount = holding.current_value * sell_ratio

                orders.append(
                    Order(
                        asset_code=sig.asset_code,
                        action=TradeAction.SELL,
                        amount=amount,
                        reason=f"Sell ratio {sell_ratio * 100:.0f}%, Signal: {sig.signal_type.name}",
                    )
                )

        if self.use_inverse_vol_weighting and "inv_weights" in locals() and inv_weights:
            # Re-scale buy amounts based on inverse volatility weights
            buy_codes = [s.asset_code for s, _, _ in buy_orders_temp]
            # filter weights to only buy_codes, then normalize
            valid_weights = {code: inv_weights.get(code, 0.0) for code in buy_codes}
            total_weight = sum(valid_weights.values())
            if total_weight > 0:
                normalized_weights = {
                    code: w / total_weight for code, w in valid_weights.items()
                }
                # total planned buy amount
                total_buy_amount = sum(amt for _, amt, _ in buy_orders_temp)

                for i, (sig, amount, _pct) in enumerate(buy_orders_temp):
                    new_amount = total_buy_amount * Decimal(
                        str(normalized_weights[sig.asset_code])
                    )
                    buy_orders_temp[i] = (
                        sig,
                        new_amount,
                        float(new_amount / total_value),
                    )

        for sig, amount, target_budget_pct in buy_orders_temp:
            # Dynamic min order threshold for small portfolios (e.g., < 10,000 TL)
            effective_min_order = min(
                self.min_order_amount_tl, total_value * Decimal("0.05")
            )
            if effective_min_order < Decimal("10.0"):
                effective_min_order = Decimal("10.0")

            if amount >= effective_min_order:
                orders.append(
                    Order(
                        asset_code=sig.asset_code,
                        action=TradeAction.BUY,
                        amount=amount,
                        reason=f"Confidence {sig.confidence}, Signal: {sig.signal_type.name}, Alloc: {target_budget_pct * 100:.1f}%",
                    )
                )

        return orders

    @staticmethod
    def cap_weights(
        weights: dict[str, float], max_weight: float = 0.25
    ) -> dict[str, float]:
        """
        Iteratively caps individual asset weights to max_weight (e.g. SPK 25% single-asset limit)
        and proportionally redistributes the excess across uncapped assets.
        """
        if not weights:
            return {}

        total_w = sum(weights.values())
        if total_w <= 0:
            return {k: 0.0 for k in weights}

        curr_weights = {k: v / total_w for k, v in weights.items()}
        capped_weights: dict[str, float] = {}
        uncapped = dict(curr_weights)

        # Iterative truncation and redistribution (max 20 iterations)
        for _ in range(20):
            exceeded = {k: v for k, v in uncapped.items() if v > max_weight}
            if not exceeded:
                break
            for k in exceeded:
                capped_weights[k] = max_weight
                del uncapped[k]

            rem_budget = 1.0 - sum(capped_weights.values())
            uncapped_sum = sum(uncapped.values())
            if uncapped_sum > 0:
                uncapped = {
                    k: (v / uncapped_sum) * rem_budget for k, v in uncapped.items()
                }
            else:
                # If all assets capped or uncapped sum is 0, assign remainder equally
                break

        res = {**capped_weights, **uncapped}
        # Final normalize
        res_total = sum(res.values())
        if res_total > 0:
            res = {k: v / res_total for k, v in res.items()}
        return res

    @classmethod
    def allocate_core_satellite(
        cls,
        core_weights: dict[str, float],
        satellite_weights: dict[str, float],
        core_budget_pct: float = 0.65,
        satellite_budget_pct: float = 0.35,
        max_asset_weight: float = 0.25,
    ) -> dict[str, float]:
        """
        Allocates capital across Core (e.g. 65% Macro/Defensive) and Satellite (e.g. 35% Equities),
        applying Capped HRP to enforce single-asset concentration limits.
        """
        capped_core = cls.cap_weights(core_weights, max_weight=max_asset_weight)
        capped_sat = cls.cap_weights(satellite_weights, max_weight=max_asset_weight)

        combined: dict[str, float] = {}
        for sym, w in capped_core.items():
            combined[sym] = combined.get(sym, 0.0) + (w * core_budget_pct)

        for sym, w in capped_sat.items():
            combined[sym] = combined.get(sym, 0.0) + (w * satellite_budget_pct)

        return cls.cap_weights(combined, max_weight=max_asset_weight)

    @staticmethod
    def export_to_model_portfolio(
        name: str,
        asset_weights: dict[str, float],
        taxonomy_bounds: dict[str, dict[str, float]] | None = None,
        drift_threshold: float = 0.05,
        source_study_id: str | None = None,
    ) -> ModelPortfolio:
        """Exports optimized asset weights and taxonomy bounds to a ModelPortfolio domain record."""
        from src.core.taxonomy import TaxonomyRegistry

        formatted_weights: dict[str, dict[str, Any]] = {}
        for symbol, weight in asset_weights.items():
            atype = TaxonomyRegistry.classify(symbol)
            formatted_weights[symbol] = {
                "target_weight": float(weight),
                "min_weight": max(0.0, float(weight) - drift_threshold),
                "max_weight": min(1.0, float(weight) + drift_threshold),
                "asset_type": atype.value if hasattr(atype, "value") else str(atype),
            }

        return ModelPortfolio(
            id=f"mp_{uuid.uuid4().hex[:8]}",
            name=name,
            source_study_id=source_study_id,
            taxonomy_bounds=taxonomy_bounds or {},
            asset_weights=formatted_weights,
            rebalance_drift_threshold=drift_threshold,
            is_active=False,
        )


class TacticalStrategicBlender:
    """Enforces Macro Asset Class Bounds (W_min, W_max) on tactical alpha orders.

    Rules (ADR 0018 / ADR 0021):
    1. Hard Macro Constraints: If an asset class is overweight (W_actual > W_max):
       - Tactical BUY orders funded from unallocated cash are suppressed.
       - Within-Class Rotation Funding: If a tactical BUY has high conviction in an overweight class,
         it is allowed ONLY IF funded by liquidating a lower-ranked holding within the same asset class.
    2. Underweight Boost: If an asset class is underweight (W_actual < W_min):
       - Tactical BUY orders receive execution priority and sizing headroom up to W_max.
    """

    def __init__(
        self,
        class_targets: dict[Any, dict[str, float]] | None = None,
        model_portfolio: ModelPortfolio | None = None,
    ):
        self.class_targets = class_targets or {}
        self.model_portfolio = model_portfolio

    def blend_orders(
        self,
        orders: list[Order],
        summary: PortfolioSummary,
        class_targets: dict[Any, dict[str, float]] | None = None,
        model_portfolio: ModelPortfolio | None = None,
    ) -> list[Order]:
        """Validates and filters orders against macro asset class allocation limits."""
        from src.core.taxonomy import TaxonomyRegistry

        active_mp = model_portfolio or self.model_portfolio
        targets: dict[Any, dict[str, float]] = {}
        if class_targets is not None:
            targets = class_targets
        elif active_mp is not None and active_mp.taxonomy_bounds:
            targets = active_mp.taxonomy_bounds
        else:
            targets = self.class_targets

        if not targets or not summary or summary.total_value <= Decimal("0"):
            return orders

        # Compute current weights per asset type
        current_weights: dict[AssetType, float] = {}
        total_val = float(summary.total_value)
        for h in summary.holdings:
            atype = getattr(h, "asset_type", None) or TaxonomyRegistry.classify(
                h.asset_code
            )
            w = (
                float(h.weight)
                if getattr(h, "weight", None) is not None
                else (float(h.current_value) / total_val)
            )
            current_weights[atype] = current_weights.get(atype, 0.0) + w

        # Calculate pending SELL liquidations per asset class in this batch to allow within-class rotation
        sell_liquidation_budget: dict[AssetType, Decimal] = {}
        for o in orders:
            if o.action == TradeAction.SELL and o.status != ExecutionStatus.REJECTED:
                atype = TaxonomyRegistry.classify(o.asset_code)
                sell_liquidation_budget[atype] = (
                    sell_liquidation_budget.get(atype, Decimal("0")) + o.amount
                )

        blended: list[Order] = []
        for o in orders:
            if o.action == TradeAction.SELL:
                blended.append(o)
                continue

            # BUY order
            atype = TaxonomyRegistry.classify(o.asset_code)
            atype_str = atype.value if hasattr(atype, "value") else str(atype)
            bounds = targets.get(atype) or targets.get(atype_str)

            if bounds is not None:
                max_w = float(bounds.get("max_weight", 1.0))
                curr_w = current_weights.get(atype, 0.0)

                if curr_w >= max_w:
                    # Overweight asset class
                    avail_rotation = sell_liquidation_budget.get(atype, Decimal("0"))
                    if avail_rotation >= o.amount and o.amount > Decimal("0"):
                        # Permitted via Within-Class Rotation Funding
                        sell_liquidation_budget[atype] -= o.amount
                        o.execution_notes = (
                            o.execution_notes + " | " if o.execution_notes else ""
                        ) + "Within-Class Rotation: Funded by liquidation"
                        blended.append(o)
                    else:
                        # Suppress: attempting to expand overweight class with new cash
                        o.status = ExecutionStatus.REJECTED
                        o.execution_notes = f"Suppressed: Macro asset class overweight ({curr_w * 100:.1f}% >= max {max_w * 100:.1f}%)."
                        blended.append(o)
                    continue

            blended.append(o)

        return blended
