import logging
import uuid
from datetime import UTC, datetime

from src.core.models import Signal, SignalType, TradeAction
from src.signals.indicators import TechnicalIndicators
from src.signals.models import SignalContext
from src.signals.protocols import IRule

logger = logging.getLogger(__name__)


class MoneyFlowRule(IRule):
    """Evaluates institutional volume and money flow dynamics (ADR 0024 / Ticket #29).

    - Triggers BUY when MFI < mfi_oversold (deeply oversold) and recent 5-day OBV slope > 0 (bullish absorption).
    - Triggers SELL when MFI > mfi_overbought (overbought) and 5-day OBV slope < 0 (distribution).
    """

    suppress_on_high_volatility: bool = True
    priority: int = 40

    def __init__(
        self,
        mfi_period: int = 14,
        mfi_oversold: float = 20.0,
        mfi_overbought: float = 80.0,
        obv_slope_period: int = 5,
    ):
        self.mfi_period = mfi_period
        self.mfi_oversold = mfi_oversold
        self.mfi_overbought = mfi_overbought
        self.obv_slope_period = obv_slope_period

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        min_required_bars = max(self.mfi_period + 1, self.obv_slope_period + 1)
        if len(ctx.price_history) < min_required_bars:
            return None

        # Check volume availability in evaluation window
        volumes = [
            float(p.volume) if p.volume is not None else 0.0
            for p in ctx.price_history
        ]
        recent_volumes = volumes[-self.mfi_period :]
        if sum(recent_volumes) <= 0.0:
            return None

        prices = [float(p.price) for p in ctx.price_history]
        highs = [
            float(p.high if p.high is not None else p.price)
            for p in ctx.price_history
        ]
        lows = [
            float(p.low if p.low is not None else p.price)
            for p in ctx.price_history
        ]

        mfi_val = ctx.get_cached_indicator(
            f"mfi_{self.mfi_period}",
            lambda: TechnicalIndicators.mfi(
                prices, highs, lows, volumes, period=self.mfi_period
            ),
        )
        if mfi_val is None:
            return None

        obv_series = ctx.get_cached_indicator(
            "obv_series",
            lambda: TechnicalIndicators.obv(prices, volumes),
        )
        if not obv_series or len(obv_series) < self.obv_slope_period + 1:
            return None

        # Recent 5-day OBV slope / delta
        obv_delta = obv_series[-1] - obv_series[-(self.obv_slope_period + 1)]

        if mfi_val < self.mfi_oversold and obv_delta > 0.0:
            return Signal(
                signal_type=SignalType.MONEY_FLOW,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=75,
                message=(
                    f"Money Flow BUY: MFI ({mfi_val:.1f}) < {self.mfi_oversold:.0f} (oversold) "
                    f"with positive {self.obv_slope_period}-day OBV accumulation (+{obv_delta:,.0f})."
                ),
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        elif mfi_val > self.mfi_overbought and obv_delta < 0.0:
            return Signal(
                signal_type=SignalType.MONEY_FLOW,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=75,
                message=(
                    f"Money Flow SELL: MFI ({mfi_val:.1f}) > {self.mfi_overbought:.0f} (overbought) "
                    f"with negative {self.obv_slope_period}-day OBV distribution ({obv_delta:,.0f})."
                ),
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )

        return None
