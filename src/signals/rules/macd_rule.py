from typing import Optional
from datetime import datetime, timezone
import uuid
from decimal import Decimal

from src.core.models import Signal, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.indicators import TechnicalIndicators
from src.signals.protocols import IRule

class MACDRule(IRule):
    def __init__(self, fast: int = 12, slow: int = 26, signal_period: int = 9):
        self.fast = fast
        self.slow = slow
        self.signal_period = signal_period

    def evaluate(self, ctx: SignalContext) -> Optional[Signal]:
        prices = [p.price for p in ctx.price_history]
        macd_result = TechnicalIndicators.macd(prices, fast=self.fast, slow=self.slow, signal=self.signal_period)
        
        if not macd_result:
            return None
            
        crossover = macd_result.get('crossover', 'NONE')
        histogram = macd_result.get('histogram', 0.0)
        
        if crossover == 'BULLISH' and histogram > 0:
            return Signal(
                signal_type=SignalType.MACD_CROSSOVER,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=65,
                message=f"MACD Bullish crossover detected (MACD: {macd_result['macd']:.4f}, Signal: {macd_result['signal']:.4f}).",
                created_at=datetime.now(timezone.utc),
                is_active=True,
                id=str(uuid.uuid4())
            )
        elif crossover == 'BEARISH' and histogram < 0:
            return Signal(
                signal_type=SignalType.MACD_CROSSOVER,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=65,
                message=f"MACD Bearish crossover detected (MACD: {macd_result['macd']:.4f}, Signal: {macd_result['signal']:.4f}).",
                created_at=datetime.now(timezone.utc),
                is_active=True,
                id=str(uuid.uuid4())
            )
            
        return None
