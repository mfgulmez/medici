from typing import Optional
from datetime import datetime, timezone
import uuid
from decimal import Decimal
import logging

from src.core.models import Signal, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.indicators import TechnicalIndicators
from src.signals.protocols import IRule

logger = logging.getLogger(__name__)


class BollingerRule(IRule):
    def __init__(self, period: int = 20, num_std: float = 2.0):
        self.period = period
        self.num_std = num_std

    def evaluate(self, ctx: SignalContext) -> Optional[Signal]:
        prices = [p.price for p in ctx.price_history]
        bb_result = TechnicalIndicators.bollinger_bands(
            prices, period=self.period, num_std=self.num_std
        )

        if not bb_result:
            return None

        percent_b = bb_result.get("percent_b", 0.5)
        bandwidth = bb_result.get("bandwidth", 1.0)

        if bandwidth < 0.04:
            logger.info(
                f"Bollinger squeeze detected for {ctx.asset_code} (Bandwidth: {bandwidth:.4f})"
            )

        if percent_b < 0:
            return Signal(
                signal_type=SignalType.BOLLINGER_BAND,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=70,
                message=f"Price ({ctx.current_price:.2f}) dropped below lower Bollinger Band ({bb_result['lower']:.2f}).",
                created_at=datetime.now(timezone.utc),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        elif percent_b > 1:
            return Signal(
                signal_type=SignalType.BOLLINGER_BAND,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=70,
                message=f"Price ({ctx.current_price:.2f}) broke above upper Bollinger Band ({bb_result['upper']:.2f}).",
                created_at=datetime.now(timezone.utc),
                is_active=True,
                id=str(uuid.uuid4()),
            )

        return None
