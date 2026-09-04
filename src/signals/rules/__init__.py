import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from src.core.models import KAPDisclosure, MarketRegime

from src.core.models import Signal, SignalType, TradeAction
from src.core.utils import normalize_rate
from src.signals.indicators import TechnicalIndicators
from src.signals.models import SignalContext
from src.signals.protocols import IRule
from src.signals.rules.bollinger_rule import BollingerRule
from src.signals.rules.fundamental_rule import FundamentalValueRule
from src.signals.rules.macd_rule import MACDRule
from src.signals.rules.money_flow_rule import MoneyFlowRule
from src.signals.rules.stop_loss_rule import (
    PortfolioDrawdownRule,
    TimeBasedStopRule,
    TrailingStopLossRule,
)


class DipBuyRule(IRule):
    suppress_on_high_volatility = True

    def __init__(
        self,
        atr_multiplier: float = 2.0,
        atr_period: int = 14,
        enable_trend_filter: bool = False,
        sma_long: int = 200,
        sma_short: int = 50,
    ):
        self.atr_multiplier = atr_multiplier
        self.atr_period = atr_period
        self.enable_trend_filter = enable_trend_filter
        self.sma_long = sma_long
        self.sma_short = sma_short

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        prices = [p.price for p in ctx.price_history]
        if not prices:
            return None

        # 1. Seasoning Gate & Adaptive Trend Filter
        if self.enable_trend_filter:
            # Unseasoned IPO gate: require at least 50 bars
            if len(prices) < 50:
                return None

            # Adaptive trend proxy: SMA50 if 50 <= len < sma_long, else SMA_long
            lookback = (
                self.sma_long
                if len(prices) >= self.sma_long
                else min(len(prices), self.sma_short)
            )
            trend_sma = sum(prices[-lookback:]) / Decimal(str(lookback))
            if ctx.current_price < trend_sma:
                return None

        highs = [p.high if p.high is not None else p.price for p in ctx.price_history]
        lows = [p.low if p.low is not None else p.price for p in ctx.price_history]

        if ctx.cost_basis > Decimal("0"):
            ref_price = ctx.cost_basis
        elif prices:
            ref_price = max(prices[-20:]) if len(prices) >= 20 else max(prices)
        else:
            return None

        atr_val = ctx.get_cached_indicator(
            f"atr_{self.atr_period}",
            lambda: TechnicalIndicators.atr(
                prices, highs, lows, period=self.atr_period
            ),
        )
        if atr_val is None or atr_val == 0:
            return None

        atr_decimal = Decimal(str(atr_val))
        target_drop = atr_decimal * Decimal(str(self.atr_multiplier))
        dip_target = ref_price - target_drop

        if ctx.current_price <= dip_target:
            diff = ref_price - ctx.current_price
            confidence = (
                min(100, 50 + int((diff / target_drop) * 20)) if target_drop > 0 else 50
            )

            # Volume Confirmation Gate (ADR 0024 / Ticket #29)
            msg_suffix = ""
            volumes = [
                float(p.volume)
                for p in ctx.price_history
                if p.volume is not None
            ]
            if len(volumes) >= 20:
                sma_vol = sum(volumes[-20:]) / 20.0
                curr_vol = volumes[-1]
                if sma_vol > 0 and curr_vol < 0.80 * sma_vol:
                    confidence = int(round(confidence * 0.70))
                    msg_suffix = f" (Volume unconfirmed: {int(curr_vol)} < 80% of 20d SMA {int(sma_vol)})"

            return Signal(
                signal_type=SignalType.DIP_BUY,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=confidence,
                message=f"Price dropped to {ctx.current_price:.2f}, below ATR target {dip_target:.2f} (ref: {ref_price:.2f}). Dip buy opportunity.{msg_suffix}",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        return None


class ProfitTakeRule(IRule):
    def __init__(
        self,
        atr_multiplier: float = 3.0,
        atr_period: int = 14,
        profit_take_ratio: float = 0.50,
    ):
        self.atr_multiplier = atr_multiplier
        self.atr_period = atr_period
        self.profit_take_ratio = profit_take_ratio

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        if ctx.cost_basis <= Decimal("0"):
            return None

        prices = [p.price for p in ctx.price_history]
        highs = [p.high if p.high is not None else p.price for p in ctx.price_history]
        lows = [p.low if p.low is not None else p.price for p in ctx.price_history]

        atr_val = ctx.get_cached_indicator(
            f"atr_{self.atr_period}",
            lambda: TechnicalIndicators.atr(
                prices, highs, lows, period=self.atr_period
            ),
        )
        if atr_val is None or atr_val == 0:
            return None

        atr_decimal = Decimal(str(atr_val))
        target_rise = atr_decimal * Decimal(str(self.atr_multiplier))
        profit_target = ctx.cost_basis + target_rise

        if ctx.current_price >= profit_target:
            diff = ctx.current_price - ctx.cost_basis
            confidence = (
                min(100, 60 + int((diff / target_rise) * 10)) if target_rise > 0 else 60
            )
            return Signal(
                signal_type=SignalType.PROFIT_TAKE,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=confidence,
                message=f"Price rose to {ctx.current_price:.2f}, above ATR target {profit_target:.2f}. Suggest taking profit on {self.profit_take_ratio * 100:.0f}% of position.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
                quantity_ratio=Decimal(str(self.profit_take_ratio)),
            )
        return None


class RSIRule(IRule):
    def __init__(self, period: int = 14, oversold: int = 30, overbought: int = 70):
        self.period = period
        self.oversold = oversold
        self.overbought = overbought

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        prices = [p.price for p in ctx.price_history]
        rsi_val = TechnicalIndicators.rsi(prices, period=self.period)
        if rsi_val is None:
            return None

        if rsi_val < self.oversold:
            return Signal(
                signal_type=SignalType.RSI,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=75,
                message=f"RSI oversold at {rsi_val:.2f}.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        elif rsi_val > self.overbought:
            return Signal(
                signal_type=SignalType.RSI,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=75,
                message=f"RSI overbought at {rsi_val:.2f}.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        return None


class SMACrossoverRule(IRule):
    def __init__(self, short_period: int = 20, long_period: int = 50):
        self.short_period = short_period
        self.long_period = long_period

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        prices = [p.price for p in ctx.price_history]
        cross = TechnicalIndicators.sma_crossover(
            prices, short_period=self.short_period, long_period=self.long_period
        )

        if cross == "GOLDEN_CROSS":
            confidence = 60
            msg_suffix = ""
            volumes = [
                float(p.volume)
                for p in ctx.price_history
                if p.volume is not None
            ]
            if len(volumes) >= 20:
                sma_vol = sum(volumes[-20:]) / 20.0
                curr_vol = volumes[-1]
                if sma_vol > 0 and curr_vol < 0.80 * sma_vol:
                    confidence = int(round(confidence * 0.70))
                    msg_suffix = f" (Volume unconfirmed: {int(curr_vol)} < 80% of 20d SMA {int(sma_vol)})"

            return Signal(
                signal_type=SignalType.SMA_CROSSOVER,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=confidence,
                message=f"SMA ({self.short_period}/{self.long_period}) Golden cross detected.{msg_suffix}",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        elif cross == "DEATH_CROSS":
            return Signal(
                signal_type=SignalType.SMA_CROSSOVER,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=60,
                message=f"SMA ({self.short_period}/{self.long_period}) Death cross detected.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        return None


class RateCutRule(IRule):
    def evaluate(self, ctx: SignalContext) -> Signal | None:
        # Normalize both rates to decimal form (0-1 range)
        # TCMB returns policy_rate as 50.0 (meaning 50%), normalize_rate converts to 0.50
        rate = float(normalize_rate(ctx.policy_rate))
        inflation = float(normalize_rate(Decimal(str(ctx.inflation_rate))))
        real_rate_spread = rate - inflation
        if real_rate_spread < 0.03:
            return Signal(
                signal_type=SignalType.RATE_CUT,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=80,
                message=f"Policy rate ({rate * 100:.2f}%) near inflation ({inflation * 100:.2f}%). Real spread: {real_rate_spread * 100:.2f}%. Potential rate cut.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        return None


class VolatilityRule(IRule):
    is_emergency = True
    priority = 100

    def __init__(self, threshold: float = 0.25):
        self.threshold = threshold

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        from src.core.models import AssetType

        if ctx.asset_type != AssetType.EQUITY:
            return None
        prices = [p.price for p in ctx.price_history]
        vol = TechnicalIndicators.annualized_volatility(prices)
        if vol is not None and vol > self.threshold:
            return Signal(
                signal_type=SignalType.HIGH_VOLATILITY,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=95,
                message=f"High volatility detected: {vol * 100:.1f}%. Capital protection activated.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        return None


class CeilingBreakRule(IRule):
    def evaluate(self, ctx: SignalContext) -> Signal | None:
        from src.core.models import AssetType

        if ctx.asset_type != AssetType.IPO:
            return None
        if not ctx.price_history or len(ctx.price_history) < 2:
            return None

        prev_close = ctx.price_history[-2].price
        if prev_close <= Decimal("0"):
            return None

        daily_change = (ctx.current_price - prev_close) / prev_close
        if daily_change < Decimal("0.095"):
            return Signal(
                signal_type=SignalType.CEILING_BREAK,
                asset_code=ctx.asset_code,
                action=TradeAction.SELL,
                confidence=90,
                message=f"Ceiling broken! Daily change is only {daily_change * 100:.2f}%. Suggest liquidating 70% of position and setting a 5% trailing stop on remainder.",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
        return None


def check_ipo_alert(
    active_ipos: list[dict[Any, Any]], market_regime: Optional["MarketRegime"] = None
) -> list[Signal]:
    """Generate IPO_ALERT signals for upcoming IPOs with regime-based confidence gating."""
    from src.core.models import MarketRegime

    signals = []

    if market_regime == MarketRegime.BULL:
        confidence = 90
        regime_note = "Strong market regime (BULL)."
    elif market_regime == MarketRegime.BEAR:
        confidence = 40
        regime_note = (
            "CAUTION: BEAR market regime detected. Elevated IPO downside risk."
        )
    else:
        confidence = 85
        regime_note = "Neutral market regime."

    for ipo in active_ipos:
        status = ipo.get("status", "")
        if status == "ACTIVE":
            sig = Signal(
                signal_type=SignalType.IPO_ALERT,
                asset_code=ipo["asset_code"],
                action=TradeAction.BUY,
                confidence=confidence,
                message=f"Active IPO: {ipo['company']}. Book building: {ipo.get('book_building_dates', 'N/A')}. {regime_note}",
                created_at=datetime.now(UTC),
                is_active=True,
                id=str(uuid.uuid4()),
            )
            signals.append(sig)
    return signals


def check_kap_alert(disc: "KAPDisclosure") -> Signal | None:
    """Generate KAP_ALERT signal based on LLM sentiment and impact score."""
    if not disc.sentiment or disc.sentiment == "NEUTRAL":
        return None

    action = TradeAction.BUY if disc.sentiment == "BULLISH" else TradeAction.SELL
    confidence = int(disc.impact_score * 100)

    if disc.sentiment == "BULLISH" and disc.impact_score >= 0.60:
        return Signal(
            signal_type=SignalType.KAP_ALERT,
            asset_code=disc.stock_code,
            action=action,
            confidence=confidence,
            message=f"[KAP] {disc.company_name} - {disc.event_type} Haber Özeti: {disc.summary_tr}",
            created_at=datetime.now(UTC),
            is_active=True,
            id=str(uuid.uuid4()),
        )
    elif disc.sentiment == "BEARISH" and disc.impact_score >= 0.60:
        return Signal(
            signal_type=SignalType.KAP_ALERT,
            asset_code=disc.stock_code,
            action=action,
            confidence=confidence,
            message=f"[KAP Risk] {disc.company_name} - {disc.event_type} Haber Özeti: {disc.summary_tr}",
            created_at=datetime.now(UTC),
            is_active=True,
            id=str(uuid.uuid4()),
        )
    return None


class StrategyRules:
    """Factory for generating rule instances based on strategy parameters."""

    def __init__(self, **kwargs: Any) -> None:
        # Trend Gating
        self.enable_trend_filter = kwargs.get("enable_trend_filter", True)
        self.sma_short = int(kwargs.get("sma_short", 50))
        self.sma_long = int(kwargs.get("sma_long", 200))

        # Support both old threshold-based config and new ATR-based config
        self.dip_buy_atr_multiplier = kwargs.get(
            "dip_buy_atr_multiplier", kwargs.get("dip_buy_threshold", 2.0)
        )
        if self.dip_buy_atr_multiplier is None:
            self.dip_buy_atr_multiplier = 2.0
        elif float(self.dip_buy_atr_multiplier) < 0:
            self.dip_buy_atr_multiplier = 2.0
        self.dip_buy_atr_multiplier = float(self.dip_buy_atr_multiplier)

        self.profit_take_atr_multiplier = float(
            kwargs.get(
                "profit_take_atr_multiplier", kwargs.get("profit_take_threshold", 3.0)
            )
            or 3.0
        )
        self.profit_take_ratio = float(kwargs.get("profit_take_ratio", 0.50))
        self.enable_trailing_stop = kwargs.get("enable_trailing_stop", True)
        self.trailing_stop_atr_multiplier = float(
            kwargs.get(
                "trailing_stop_atr_multiplier",
                kwargs.get("trailing_stop_atr_mult", 2.5),
            )
        )
        self.cooldown_days = int(kwargs.get("cooldown_days", 3))
        self.min_holding_bars = int(kwargs.get("min_holding_bars", 2))

        self.rsi_oversold = kwargs.get("rsi_oversold", 30)
        self.rsi_overbought = kwargs.get("rsi_overbought", 70)
        self.rsi_period = kwargs.get("rsi_period", 14)
        self.atr_period = kwargs.get("atr_period", 14)

        self.trailing_stop_atr_mult = self.trailing_stop_atr_multiplier
        self.trailing_stop_fixed_pct = kwargs.get("trailing_stop_fixed_pct", 0.08)
        self.max_drawdown_pct = kwargs.get("max_drawdown_pct", 0.15)
        self.max_holding_days = kwargs.get("max_holding_days", 60)
        self.macd_fast = kwargs.get("macd_fast", 12)
        self.macd_slow = kwargs.get("macd_slow", 26)
        self.macd_signal = kwargs.get("macd_signal", 9)
        self.bollinger_period = kwargs.get("bollinger_period", 20)
        self.bollinger_std = kwargs.get("bollinger_std", 2.0)

    def get_tunable_params(self) -> dict[str, Any]:
        """Return dictionary of tunable strategy parameters and their current values."""
        return {
            "enable_trend_filter": self.enable_trend_filter,
            "sma_short": self.sma_short,
            "sma_long": self.sma_long,
            "dip_buy_atr_multiplier": self.dip_buy_atr_multiplier,
            "profit_take_atr_multiplier": self.profit_take_atr_multiplier,
            "profit_take_ratio": self.profit_take_ratio,
            "enable_trailing_stop": self.enable_trailing_stop,
            "trailing_stop_atr_multiplier": self.trailing_stop_atr_multiplier,
            "rsi_oversold": self.rsi_oversold,
            "rsi_overbought": self.rsi_overbought,
            "rsi_period": self.rsi_period,
            "atr_period": self.atr_period,
            "cooldown_days": self.cooldown_days,
            "min_holding_bars": self.min_holding_bars,
            "trailing_stop_atr_mult": self.trailing_stop_atr_mult,
            "trailing_stop_fixed_pct": self.trailing_stop_fixed_pct,
            "max_drawdown_pct": self.max_drawdown_pct,
            "max_holding_days": self.max_holding_days,
            "macd_fast": self.macd_fast,
            "macd_slow": self.macd_slow,
            "macd_signal": self.macd_signal,
            "bollinger_period": self.bollinger_period,
            "bollinger_std": self.bollinger_std,
        }

    def get_rules(self) -> list[IRule]:
        """Returns a configured list of rules."""
        return [
            DipBuyRule(
                atr_multiplier=self.dip_buy_atr_multiplier,
                atr_period=self.atr_period,
                enable_trend_filter=self.enable_trend_filter,
                sma_long=self.sma_long,
                sma_short=self.sma_short,
            ),
            ProfitTakeRule(
                atr_multiplier=self.profit_take_atr_multiplier,
                atr_period=self.atr_period,
                profit_take_ratio=self.profit_take_ratio,
            ),
            RSIRule(
                period=self.rsi_period,
                oversold=self.rsi_oversold,
                overbought=self.rsi_overbought,
            ),
            SMACrossoverRule(short_period=self.sma_short, long_period=self.sma_long),
            RateCutRule(),
            VolatilityRule(),
            CeilingBreakRule(),
            MACDRule(
                fast=self.macd_fast, slow=self.macd_slow, signal_period=self.macd_signal
            ),
            BollingerRule(period=self.bollinger_period, num_std=self.bollinger_std),
            TrailingStopLossRule(
                atr_multiplier=self.trailing_stop_atr_mult,
                atr_period=self.atr_period,
                fixed_pct=self.trailing_stop_fixed_pct,
            ),
            PortfolioDrawdownRule(max_drawdown_pct=self.max_drawdown_pct),
            TimeBasedStopRule(
                max_holding_days=self.max_holding_days, min_return_pct=0.0
            ),
            MoneyFlowRule(),
            FundamentalValueRule(),
        ]
