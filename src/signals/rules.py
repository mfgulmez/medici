from decimal import Decimal
from datetime import datetime, timezone
import uuid
from typing import Optional

from src.core.models import Signal, SignalType, TradeAction, MarketRegime, KAPDisclosure
from src.signals.models import SignalContext
from src.signals.indicators import TechnicalIndicators

class StrategyRules:
    """Implements the barbell strategy's decision rules."""
    
    def __init__(self, dip_buy_threshold: float = -0.10,
                 profit_take_threshold: float = 0.20,
                 profit_take_ratio: float = 0.25,
                 rsi_oversold: int = 30,
                 rsi_overbought: int = 70):
        self.dip_buy_threshold = dip_buy_threshold
        self.profit_take_threshold = profit_take_threshold
        self.profit_take_ratio = profit_take_ratio
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought
    
    def _create_signal(self, ctx: SignalContext, sig_type: SignalType, action: TradeAction, confidence: int, message: str) -> Signal:
        return Signal(
            signal_type=sig_type,
            asset_code=ctx.asset_code,
            action=action,
            confidence=confidence,
            message=message,
            created_at=datetime.now(timezone.utc),
            is_active=True,
            id=str(uuid.uuid4())
        )
    
    def check_dip_buy(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate DIP_BUY signal if price dropped > threshold from cost basis."""
        if ctx.cost_basis <= Decimal('0'):
            return None
        
        change = TechnicalIndicators.price_change_pct(ctx.current_price, ctx.cost_basis)
        if change <= self.dip_buy_threshold:
            # Confidence scales with the size of the dip
            magnitude = abs(change)
            confidence = min(100, 50 + int((magnitude - abs(self.dip_buy_threshold)) * 200))
            return self._create_signal(
                ctx, SignalType.DIP_BUY, TradeAction.BUY, confidence,
                f"Price dropped {change*100:.2f}%. Dip buy opportunity."
            )
        return None
    
    def check_profit_take(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate PROFIT_TAKE signal if price rose > threshold from cost basis."""
        if ctx.cost_basis <= Decimal('0'):
            return None
            
        change = TechnicalIndicators.price_change_pct(ctx.current_price, ctx.cost_basis)
        if change >= self.profit_take_threshold:
            confidence = min(100, 60 + int((change - self.profit_take_threshold) * 100))
            return self._create_signal(
                ctx, SignalType.PROFIT_TAKE, TradeAction.SELL, confidence,
                f"Price rose {change*100:.2f}%. Suggest taking profit on {self.profit_take_ratio*100:.0f}% of position."
            )
        return None
    
    def check_rsi(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate RSI signal if overbought or oversold."""
        prices = [p.price for p in ctx.price_history]
        rsi_val = TechnicalIndicators.rsi(prices)
        if rsi_val is None:
            return None
            
        if rsi_val < self.rsi_oversold:
            return self._create_signal(
                ctx, SignalType.RSI, TradeAction.BUY, 75,
                f"RSI oversold at {rsi_val:.2f}."
            )
        elif rsi_val > self.rsi_overbought:
            return self._create_signal(
                ctx, SignalType.RSI, TradeAction.SELL, 75,
                f"RSI overbought at {rsi_val:.2f}."
            )
        return None
    
    def check_sma_crossover(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate SMA_CROSSOVER signal on golden/death cross."""
        prices = [p.price for p in ctx.price_history]
        cross = TechnicalIndicators.sma_crossover(prices)
        
        if cross == 'GOLDEN_CROSS':
            return self._create_signal(
                ctx, SignalType.SMA_CROSSOVER, TradeAction.BUY, 60,
                "Golden cross detected."
            )
        elif cross == 'DEATH_CROSS':
            return self._create_signal(
                ctx, SignalType.SMA_CROSSOVER, TradeAction.SELL, 60,
                "Death cross detected."
            )
        return None
    
    def check_rate_cut(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate RATE_CUT signal when policy_rate approaches inflation."""
        rate = float(ctx.policy_rate)
        if (rate - ctx.inflation_rate) < 0.03:
            return self._create_signal(
                ctx, SignalType.RATE_CUT, TradeAction.BUY, 80,
                f"Policy rate ({rate*100:.2f}%) near inflation ({ctx.inflation_rate*100:.2f}%). Potential rate cut."
            )
        return None

    def check_volatility(self, ctx: SignalContext, threshold: float = 0.25) -> Optional[Signal]:
        """Generate HIGH_VOLATILITY signal if annualized volatility > threshold."""
        prices = [p.price for p in ctx.price_history]
        vol = TechnicalIndicators.annualized_volatility(prices)
        if vol is not None and vol > threshold:
            return self._create_signal(
                ctx, SignalType.HIGH_VOLATILITY, TradeAction.SELL, 95,
                f"High volatility detected: {vol*100:.1f}%. Capital protection activated."
            )
        return None

    def check_ipo_alert(self, active_ipos: list[dict], market_regime: MarketRegime = MarketRegime.NEUTRAL) -> list[Signal]:
        """Generate IPO_ALERT signals for upcoming IPOs with regime-based confidence gating."""
        signals = []

        if market_regime == MarketRegime.BULL:
            confidence = 90
            regime_note = "Strong market regime (BULL)."
        elif market_regime == MarketRegime.BEAR:
            confidence = 40
            regime_note = "CAUTION: BEAR market regime detected. Elevated IPO downside risk."
        else:
            confidence = 85
            regime_note = "Neutral market regime."

        for ipo in active_ipos:
            status = ipo.get('status', '')
            # Only ACTIVE (Talep Toplanıyor) IPOs should be actionable signals.
            if status == 'ACTIVE':
                sig = Signal(
                    signal_type=SignalType.IPO_ALERT,
                    asset_code=ipo['asset_code'],
                    action=TradeAction.BUY,
                    confidence=confidence,
                    message=f"Active IPO: {ipo['company']}. Book building: {ipo.get('book_building_dates', 'N/A')}. {regime_note}",
                    created_at=datetime.now(timezone.utc),
                    is_active=True,
                    id=str(uuid.uuid4())
                )
                signals.append(sig)
        return signals

    def check_ceiling_break(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate CEILING_BREAK signal if an IPO stock fails to hit +10% limit up."""
        if not ctx.price_history or len(ctx.price_history) < 2:
            return None

        # In Turkish markets, ceiling is ~+10%. If today's change is < 9.5%, it broke the ceiling.
        prev_close = ctx.price_history[-2].price
        if prev_close <= Decimal('0'):
            return None

        daily_change = (ctx.current_price - prev_close) / prev_close
        if daily_change < Decimal('0.095'):
            return self._create_signal(
                ctx, SignalType.CEILING_BREAK, TradeAction.SELL, 90,
                f"Ceiling broken! Daily change is only {daily_change*100:.2f}%. "
                f"Suggest liquidating 70% of position and setting a 5% trailing stop on remainder."
            )
        return None

    def check_taban_lockup(self, ctx: SignalContext) -> Optional[Signal]:
        """Generate TABAN_LOCKUP signal if an equity asset drops <= -9.5% (BIST limit down)."""
        if not ctx.price_history or len(ctx.price_history) < 2:
            return None

        prev_close = ctx.price_history[-2].price
        if prev_close <= Decimal('0'):
            return None

        daily_change = (ctx.current_price - prev_close) / prev_close
        if daily_change <= Decimal('-0.095'):
            return self._create_signal(
                ctx, SignalType.TABAN_LOCKUP, TradeAction.SELL, 95,
                f"HIGH RISK: Taban limit down detected ({daily_change*100:.2f}%). "
                f"Sell execution in İşCep may be blocked due to BIST taban liquidity lockup."
            )
        return None

    def check_cutoff_warning(self, ctx: SignalContext, eval_time: Optional[datetime] = None) -> Optional[Signal]:
        """Generate CUTOFF_WARNING if signal evaluation occurs after 13:30 TEFAS cutoff time."""
        now = eval_time or datetime.now()
        # TEFAS order cutoff is 13:30 (13 hours, 30 mins)
        cutoff_hour = 13
        cutoff_minute = 30
        
        current_minute_of_day = now.hour * 60 + now.minute
        cutoff_minute_of_day = cutoff_hour * 60 + cutoff_minute

        if current_minute_of_day > cutoff_minute_of_day:
            return self._create_signal(
                ctx, SignalType.CUTOFF_WARNING, TradeAction.SELL, 50,
                f"Evaluated at {now.strftime('%H:%M')}, past the 13:30 TEFAS cutoff window. "
                f"Orders placed on İşCep will slip to T+1 business day execution."
            )
        return None

    def check_kap_alert(self, disc: KAPDisclosure) -> Optional[Signal]:
        """Generate KAP_ALERT signal based on LLM sentiment and impact score."""
        if not disc.sentiment or disc.sentiment == 'NEUTRAL':
            return None

        action = TradeAction.BUY if disc.sentiment == 'BULLISH' else TradeAction.SELL
        confidence = int(disc.impact_score * 100)

        if disc.sentiment == 'BULLISH' and disc.impact_score >= 0.60:
            return Signal(
                signal_type=SignalType.KAP_ALERT,
                asset_code=disc.stock_code,
                action=action,
                confidence=confidence,
                message=f"[KAP] {disc.company_name} - {disc.event_type} Haber Özeti: {disc.summary_tr}",
                created_at=datetime.now(timezone.utc),
                is_active=True,
                id=str(uuid.uuid4())
            )
        elif disc.sentiment == 'BEARISH' and disc.impact_score >= 0.60:
            return Signal(
                signal_type=SignalType.KAP_ALERT,
                asset_code=disc.stock_code,
                action=action,
                confidence=confidence,
                message=f"[KAP Risk] {disc.company_name} - {disc.event_type} Haber Özeti: {disc.summary_tr}",
                created_at=datetime.now(timezone.utc),
                is_active=True,
                id=str(uuid.uuid4())
            )
        return None

