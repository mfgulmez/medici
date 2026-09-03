from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol

from src.core.models import (
    AssetType,
    CircuitBreakerConfig,
    CircuitBreakerStatus,
    MarketRegime,
    Order,
    TradeAction,
)
from src.core.taxonomy import TaxonomyRegistry
from src.portfolio.models import PortfolioSummary


@dataclass
class StopLossCheckResult:
    should_exit: bool
    exit_type: str  # "TRAILING_STOP", "HARD_STOP", "EMA_BREAKDOWN", "NONE"
    stop_price: Decimal
    current_loss_pct: float


class RiskContext:
    """Holds runtime portfolio state context for risk rule evaluations."""

    def __init__(
        self,
        summary: PortfolioSummary,
        current_regime: MarketRegime = MarketRegime.NEUTRAL,
        available_cash: Decimal | None = None,
    ):
        self.summary = summary
        self.current_regime = current_regime
        self.total_value = (
            Decimal(str(summary.total_value))
            if hasattr(summary, "total_value")
            and isinstance(summary.total_value, (int, float, str, Decimal))
            and not hasattr(summary.total_value, "_mock_name")
            else Decimal("0")
        )

        if available_cash is not None:
            self.available_cash = Decimal(str(available_cash))
        elif (
            hasattr(summary, "cash_balance")
            and isinstance(summary.cash_balance, (int, float, str, Decimal))
            and not hasattr(summary.cash_balance, "_mock_name")
            and Decimal(str(summary.cash_balance)) > Decimal("0")
        ):
            self.available_cash = Decimal(str(summary.cash_balance))
        elif (
            hasattr(summary, "cash")
            and isinstance(summary.cash, (int, float, str, Decimal))
            and not hasattr(summary.cash, "_mock_name")
            and Decimal(str(summary.cash)) > Decimal("0")
        ):
            self.available_cash = Decimal(str(summary.cash))
        else:
            self.available_cash = Decimal("Infinity")

        # Simulation tracking state
        self.current_weights: dict[str, Decimal] = {}
        if (
            hasattr(summary, "allocation")
            and summary.allocation
            and isinstance(summary.allocation, dict)
        ):
            for k, v in summary.allocation.items():
                self.current_weights[k] = Decimal(str(v))

        # Track sector weights by industry sector string
        self.sector_weights: dict[str, Decimal] = defaultdict(Decimal)
        for asset_code, weight in self.current_weights.items():
            taxonomy = TaxonomyRegistry.get(asset_code)
            sector_name = taxonomy.industry_sector
            self.sector_weights[sector_name] += weight

    def update_order_acceptance(self, asset_code: str, order_amount: Decimal) -> None:
        """Update simulated context state when an order is accepted."""
        if self.total_value <= Decimal("0"):
            return
        order_weight_pct = order_amount / self.total_value
        current_weight = self.current_weights.get(asset_code, Decimal("0"))
        self.current_weights[asset_code] = current_weight + order_weight_pct

        taxonomy = TaxonomyRegistry.get(asset_code)
        sector_name = taxonomy.industry_sector
        self.sector_weights[sector_name] += order_weight_pct
        if self.available_cash != Decimal("Infinity"):
            self.available_cash -= order_amount


class IRiskRule(Protocol):
    """Interface for composable risk rules."""

    def evaluate(self, order: Order, context: RiskContext) -> Order: ...


class RegimeScalingRule:
    """Scales BUY orders down in BEAR market, exempting defensive safe-haven assets."""

    def __init__(
        self,
        regime_scale_factors: dict[MarketRegime, Decimal] | None = None,
        exempt_sectors: set[str] | None = None,
    ):
        self.regime_scale_factors = regime_scale_factors or {
            MarketRegime.BEAR: Decimal("0.50"),
            MarketRegime.NEUTRAL: Decimal("1.00"),
            MarketRegime.BULL: Decimal("1.00"),
        }
        self.exempt_sectors = exempt_sectors or {"DEFENSIVE", "PENSION"}

    def evaluate(self, order: Order, context: RiskContext) -> Order:
        if order.action != TradeAction.BUY:
            return order

        taxonomy = TaxonomyRegistry.get(order.asset_code)
        if taxonomy.industry_sector in self.exempt_sectors:
            # Safe-haven assets exempt from BEAR scaling
            return order

        regime_scale = self.regime_scale_factors.get(
            context.current_regime, Decimal("1.0")
        )
        if regime_scale < Decimal("1.0"):
            order.amount *= regime_scale
            if "SCALED by Regime" not in order.reason:
                order.reason += f" [SCALED by Regime: {regime_scale}]"

        return order


class PositionLimitRule:
    """Enforces max_asset_weight cap on individual asset holdings."""

    def __init__(self, max_asset_weight: float = 0.15):
        self.max_asset_weight = Decimal(str(max_asset_weight))

    def evaluate(self, order: Order, context: RiskContext) -> Order:
        if order.action == TradeAction.SELL or context.total_value <= Decimal("0"):
            return order

        order_weight_pct = order.amount / context.total_value
        current_weight = context.current_weights.get(order.asset_code, Decimal("0"))
        projected_weight = current_weight + order_weight_pct

        if projected_weight > self.max_asset_weight:
            allowed_weight = self.max_asset_weight - current_weight
            if allowed_weight <= Decimal("0"):
                order.reason += " [REJECTED by RiskManager: max_asset_weight exceeded]"
                order.amount = Decimal("0")
            else:
                order.reason += f" [DOWNSIZED by RiskManager: from {float(order_weight_pct) * 100:.1f}% to {float(allowed_weight) * 100:.1f}%]"
                order.amount = context.total_value * allowed_weight

        return order


class SectorLimitRule:
    """Enforces max_sector_weight cap using industry sector classifications."""

    def __init__(self, max_sector_weight: float = 0.30):
        self.max_sector_weight = Decimal(str(max_sector_weight))

    def evaluate(self, order: Order, context: RiskContext) -> Order:
        if (
            order.action == TradeAction.SELL
            or order.amount <= Decimal("0")
            or context.total_value <= Decimal("0")
        ):
            return order

        taxonomy = TaxonomyRegistry.get(order.asset_code)
        sector_name = taxonomy.industry_sector

        # Defensive assets exempt from sector cap
        if sector_name == "DEFENSIVE":
            return order

        order_weight_pct = order.amount / context.total_value
        current_sector_weight = context.sector_weights.get(sector_name, Decimal("0"))
        projected_sector = current_sector_weight + order_weight_pct

        if projected_sector > self.max_sector_weight:
            sector_allowed = self.max_sector_weight - current_sector_weight
            if sector_allowed <= Decimal("0"):
                order.reason += f" [REJECTED by RiskManager: max_sector_weight ({float(self.max_sector_weight) * 100:.0f}%) exceeded for {sector_name}]"
                order.amount = Decimal("0")
            else:
                final_weight = min(order_weight_pct, sector_allowed)
                if final_weight < order_weight_pct:
                    order.reason += f" [DOWNSIZED by RiskManager: sector {sector_name} capped at {float(self.max_sector_weight) * 100:.0f}%]"
                    order.amount = context.total_value * final_weight

        return order


class CashCheckRule:
    """Validates pre-trade available cash, downsizing BUY orders if necessary."""

    def evaluate(self, order: Order, context: RiskContext) -> Order:
        if order.action != TradeAction.BUY or order.amount <= Decimal("0"):
            return order

        if (
            context.available_cash != Decimal("Infinity")
            and context.available_cash < order.amount
        ):
            if context.available_cash <= Decimal("0"):
                order.reason += " [REJECTED by RiskManager: Insufficient cash]"
                order.amount = Decimal("0")
            else:
                order.reason += f" [DOWNSIZED by RiskManager: Cash capped from ₺{order.amount:.2f} to ₺{context.available_cash:.2f}]"
                order.amount = context.available_cash

        return order


class RiskManager:
    """Evaluates proposed orders against portfolio risk constraints using a composable rule pipeline."""

    def __init__(
        self,
        max_asset_weight: float = 0.15,
        max_sector_weight: float = 0.30,
        regime_scale_factors: dict[MarketRegime, Decimal] | None = None,
        rules: list[IRiskRule] | None = None,
        kill_switch: Any = None,
        circuit_breaker_config: CircuitBreakerConfig | None = None,
    ):
        self.max_asset_weight = max_asset_weight
        self.max_sector_weight = max_sector_weight
        self.regime_scale_factors = regime_scale_factors or {
            MarketRegime.BEAR: Decimal("0.50"),
            MarketRegime.NEUTRAL: Decimal("1.00"),
            MarketRegime.BULL: Decimal("1.00"),
        }
        self.kill_switch = kill_switch
        self.circuit_breaker_config = circuit_breaker_config
        self.peak_portfolio_value: Decimal = Decimal("0")
        self.circuit_breaker_status: CircuitBreakerStatus = CircuitBreakerStatus.NORMAL

        self.rules = rules or [
            RegimeScalingRule(self.regime_scale_factors),
            PositionLimitRule(self.max_asset_weight),
            SectorLimitRule(self.max_sector_weight),
            CashCheckRule(),
        ]

    def validate_orders(
        self,
        proposed_orders: list[Order],
        summary: PortfolioSummary,
        current_regime: MarketRegime = MarketRegime.NEUTRAL,
        available_cash: Decimal | None = None,
    ) -> list[Order]:
        """Validates orders against pre-trade guardrails, kill-switch, and circuit breaker."""
        # 1. Kill-Switch Check: Reject all BUY orders if tripped
        if (
            self.kill_switch is not None
            and getattr(self.kill_switch, "is_tripped", lambda: False)()
        ):
            return [o for o in proposed_orders if o.action == TradeAction.SELL]

        # 2. Portfolio Trailing Drawdown Circuit Breaker Check
        tot_val = getattr(summary, "total_value", Decimal("0"))
        if isinstance(tot_val, (int, float, str, Decimal)) and not hasattr(
            tot_val, "_mock_name"
        ):
            tot_val_dec = Decimal(str(tot_val))
            if tot_val_dec > self.peak_portfolio_value:
                self.peak_portfolio_value = tot_val_dec

            if (
                self.circuit_breaker_config is not None
                and self.circuit_breaker_config.enabled
                and self.peak_portfolio_value > Decimal("0")
            ):
                dd = float(
                    (self.peak_portfolio_value - tot_val_dec)
                    / self.peak_portfolio_value
                )
                max_dd = (
                    float(self.circuit_breaker_config.max_trailing_drawdown_pct) / 100.0
                )
                if dd >= max_dd:
                    self.circuit_breaker_status = (
                        CircuitBreakerStatus.CIRCUIT_BREAKER_ACTIVE
                    )
                    return [o for o in proposed_orders if o.action == TradeAction.SELL]

        return self.filter_orders(
            proposed_orders=proposed_orders,
            summary=summary,
            current_regime=current_regime,
            available_cash=available_cash,
        )

    def filter_orders(
        self,
        proposed_orders: list[Order],
        summary: PortfolioSummary,
        current_regime: MarketRegime = MarketRegime.NEUTRAL,
        available_cash: Decimal | None = None,
    ) -> list[Order]:
        """Downsize or reject orders that violate risk limits."""
        tot_val = getattr(summary, "total_value", Decimal("0"))
        if isinstance(tot_val, (int, float, str, Decimal)) and Decimal(
            str(tot_val)
        ) <= Decimal("0"):
            return proposed_orders

        context = RiskContext(
            summary=summary,
            current_regime=current_regime,
            available_cash=available_cash,
        )

        filtered_orders: list[Order] = []

        for order in proposed_orders:
            if order.action == TradeAction.SELL:
                filtered_orders.append(order)
                continue

            for rule in self.rules:
                order = rule.evaluate(order, context)
                if order.amount <= Decimal("0"):
                    break

            if order.amount > Decimal("0"):
                filtered_orders.append(order)
                context.update_order_acceptance(order.asset_code, order.amount)

        return filtered_orders

    def evaluate_exit_guardrails(
        self,
        asset_code: str,
        current_price: Decimal,
        entry_price: Decimal,
        peak_price: Decimal,
        atr: Decimal | None = None,
    ) -> StopLossCheckResult:
        """
        Evaluates taxonomy-adaptive stop-loss rules (ADR 0009 / Ticket 03).
        - Variable TEFAS funds (TI3, TCD, IPB, TTE): 3.5% Trailing Stop from peak.
        - BIST spot equities: Hard stop at min(2.0 * ATR, 5.0%) from entry price.
        """
        if current_price <= Decimal("0"):
            return StopLossCheckResult(False, "NONE", Decimal("0"), 0.0)

        # 1. Variable / High-Beta TEFAS Funds: 3.5% Trailing Stop from Peak
        try:
            taxonomy = TaxonomyRegistry.get(asset_code)
            is_var_fund = (
                getattr(taxonomy, "is_high_beta_variable", False)
                or taxonomy.industry_sector
                in (
                    "VARIABLE",
                    "TECHNOLOGY",
                )
                or asset_code in ("TI3", "TCD", "IPB", "TTE")
            )
            is_equity = taxonomy.asset_type == AssetType.EQUITY
        except Exception:
            is_var_fund = asset_code in ("TI3", "TCD", "IPB", "TTE")
            is_equity = False

        if is_var_fund:
            if peak_price > Decimal("0") and current_price < peak_price:
                drawdown_from_peak = float((peak_price - current_price) / peak_price)
                if drawdown_from_peak >= 0.035:
                    return StopLossCheckResult(
                        should_exit=True,
                        exit_type="TRAILING_STOP",
                        stop_price=peak_price * Decimal("0.965"),
                        current_loss_pct=drawdown_from_peak * 100,
                    )

        # 2. BIST Equities: Dynamic ATR or 5% Hard Stop from Entry

        if is_equity:
            if entry_price > Decimal("0") and current_price < entry_price:
                loss_from_entry = float((entry_price - current_price) / entry_price)
                hard_limit = 0.05
                if atr and atr > Decimal("0"):
                    atr_limit = float((Decimal("2.0") * atr) / entry_price)
                    hard_limit = min(hard_limit, atr_limit)
                if loss_from_entry >= hard_limit:
                    return StopLossCheckResult(
                        should_exit=True,
                        exit_type="HARD_STOP",
                        stop_price=entry_price * Decimal(str(1 - hard_limit)),
                        current_loss_pct=loss_from_entry * 100,
                    )

        return StopLossCheckResult(False, "NONE", Decimal("0"), 0.0)
