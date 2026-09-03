from datetime import UTC, date, datetime
from decimal import Decimal

from src.core.models import AssetType, Signal, SignalType, TradeAction
from src.signals.indicators import TechnicalIndicators
from src.signals.models import SignalContext
from src.signals.protocols import IRule


class TrailingStopLossRule(IRule):
    is_emergency = True
    priority = 100

    def __init__(
        self, atr_multiplier: float = 2.0, atr_period: int = 14, fixed_pct: float = 0.08
    ):
        self.atr_multiplier = atr_multiplier
        self.atr_period = atr_period
        self.fixed_pct = fixed_pct

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        if ctx.cost_basis <= Decimal("0"):
            return None

        prices = [p.price for p in ctx.price_history]
        highs = [p.high if p.high is not None else p.price for p in ctx.price_history]
        lows = [p.low if p.low is not None else p.price for p in ctx.price_history]
        atr_val = ctx.get_cached_indicator(
            f"atr_{self.atr_period}",
            lambda: TechnicalIndicators.atr(prices, highs, lows, self.atr_period),
        )

        atr_stop = Decimal("0")
        if atr_val is not None:
            atr_stop = Decimal(str(atr_val)) * Decimal(str(self.atr_multiplier))

        fixed_stop = ctx.cost_basis * Decimal(str(self.fixed_pct))

        stop_distance = max(atr_stop, fixed_stop)
        stop_price = ctx.cost_basis - stop_distance

        if ctx.current_price < stop_price:
            return Signal(
                signal_type=SignalType.STOP_LOSS,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=95,
                message=f"Price {ctx.current_price} dropped below stop price {stop_price} (stop distance: {stop_distance})",
                created_at=datetime.now(UTC),
            )

        return None


class PortfolioDrawdownRule(IRule):
    is_emergency = True
    priority = 90

    def __init__(self, max_drawdown_pct: float = 0.15):
        self.max_drawdown_pct = max_drawdown_pct

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        if ctx.asset_type != AssetType.EQUITY:
            return None

        if ctx.portfolio_drawdown > self.max_drawdown_pct:
            return Signal(
                signal_type=SignalType.HIGH_VOLATILITY,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=90,
                message=f"Portfolio drawdown {ctx.portfolio_drawdown:.2%} exceeds maximum allowed {self.max_drawdown_pct:.2%}",
                created_at=datetime.now(UTC),
            )

        return None


class TimeBasedStopRule(IRule):
    def __init__(self, max_holding_days: int = 60, min_return_pct: float = 0.0):
        self.max_holding_days = max_holding_days
        self.min_return_pct = min_return_pct

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        if ctx.cost_basis <= Decimal("0") or not ctx.price_history:
            return None

        first_price = ctx.price_history[0]
        current_dt = ctx.price_history[-1].date
        current_date = current_dt if isinstance(current_dt, date) else current_dt.date()
        first_date = (
            first_price.date
            if isinstance(first_price.date, date)
            else first_price.date.date()
        )
        holding_period = (current_date - first_date).days

        current_return = float((ctx.current_price - ctx.cost_basis) / ctx.cost_basis)

        if (
            holding_period > self.max_holding_days
            and current_return < self.min_return_pct
        ):
            return Signal(
                signal_type=SignalType.TIME_EXIT,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=65,
                message=f"Position held for {holding_period} days (> {self.max_holding_days}) with return {current_return:.2%} (< {self.min_return_pct:.2%})",
                created_at=datetime.now(UTC),
            )

        return None
