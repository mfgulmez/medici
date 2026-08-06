import pytest
from decimal import Decimal
from datetime import date, datetime
from unittest.mock import patch

from src.core.models import (
    MarketRegime,
    SignalType,
    TradeAction,
    AssetType,
    PricePoint,
    KAPDisclosure,
)
from src.signals.rules import (
    StrategyRules,
    DipBuyRule,
    ProfitTakeRule,
    RSIRule,
    SMACrossoverRule,
    RateCutRule,
    VolatilityRule,
    CeilingBreakRule,
    check_kap_alert,
)
from src.signals.models import SignalContext


@patch("src.signals.rules.TechnicalIndicators.atr", return_value=1.0)
def test_check_dip_buy_triggered(mock_atr):
    rules = StrategyRules(dip_buy_atr_multiplier=2.0)
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # Target drop = 1.0 * 2.0 = 2.0. Cost basis = 10.0. Dip target = 8.0.
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("7.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = DipBuyRule().evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.DIP_BUY
    assert sig.action == TradeAction.BUY
    assert "below ATR target 8.00" in sig.message


@patch("src.signals.rules.TechnicalIndicators.atr", return_value=1.0)
def test_check_dip_buy_not_triggered(mock_atr):
    rules = StrategyRules(dip_buy_atr_multiplier=2.0)
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # Dip target = 8.0. Current price = 8.5. Not triggered.
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("8.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = DipBuyRule().evaluate(ctx)
    assert sig is None


@patch("src.signals.rules.TechnicalIndicators.atr", return_value=1.0)
def test_check_dip_buy_unowned_asset_market_dip(mock_atr):
    rules = StrategyRules(dip_buy_atr_multiplier=2.0)
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # Cost basis = 0.0 (unowned asset). Recent peak = 10.0. ATR = 1.0, multiplier = 2.0 -> target = 8.0. Current price = 7.50 -> triggered!
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("7.50"),
        cost_basis=Decimal("0.00"),
        price_history=history,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = DipBuyRule().evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.DIP_BUY
    assert sig.action == TradeAction.BUY


@patch("src.signals.rules.TechnicalIndicators.atr", return_value=1.0)
def test_check_profit_take_triggered(mock_atr):
    rules = StrategyRules(profit_take_atr_multiplier=3.0)
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # Target rise = 1.0 * 3.0 = 3.0. Cost basis = 10.0. Profit target = 13.0.
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("13.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = ProfitTakeRule().evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.PROFIT_TAKE
    assert sig.action == TradeAction.SELL
    assert "above ATR target 13.00" in sig.message


def test_check_rsi():
    rules = StrategyRules(rsi_oversold=30, rsi_overbought=70)
    # Generate 15 points to calculate RSI 14
    # All up -> RSI 100
    history_up = [
        PricePoint(date=date(2026, 1, i), price=Decimal(str(10 + i)))
        for i in range(1, 17)
    ]
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("26.00"),
        cost_basis=Decimal("10.00"),
        price_history=history_up,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig_ob = RSIRule().evaluate(ctx)
    assert sig_ob is not None
    assert sig_ob.action == TradeAction.SELL

    # All down -> RSI 0
    history_down = [
        PricePoint(date=date(2026, 1, i), price=Decimal(str(30 - i)))
        for i in range(1, 17)
    ]
    ctx.price_history = history_down
    sig_os = RSIRule().evaluate(ctx)
    assert sig_os is not None
    assert sig_os.action == TradeAction.BUY


def test_check_ceiling_break():
    rules = StrategyRules()
    # Prev close 10. Current price 9.50 (-5% from 10, ceiling broken since < 9.5%)
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("9.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    ctx = SignalContext(
        asset_code="IPO1",
        asset_type=AssetType.IPO,
        current_price=Decimal("9.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = CeilingBreakRule().evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.CEILING_BREAK
    assert sig.action == TradeAction.SELL

    # Current price 10.99 (9.9% up -> ceiling preserved)
    ctx.current_price = Decimal("10.99")
    sig2 = CeilingBreakRule().evaluate(ctx)
    assert sig2 is None


def test_check_kap_alert():
    rules = StrategyRules()
    disc = KAPDisclosure(
        disclosure_index=1,
        stock_code="TIE",
        company_name="TIE AS",
        subject="Ozel Durum",
        summary="Haber Detayi",
        publish_date=datetime.now(),
        disclosure_class="Ozel Durum",
        event_type="Ozel Durum",
        sentiment="BULLISH",
        impact_score=0.85,
        summary_tr="Iyi Haber",
        urgency="NORMAL",
    )
    sig = check_kap_alert(disc)
    assert sig is not None
    assert sig.signal_type == SignalType.KAP_ALERT
    assert sig.action == TradeAction.BUY
    assert sig.confidence == 85


@patch(
    "src.signals.rules.TechnicalIndicators.sma_crossover", return_value="GOLDEN_CROSS"
)
def test_check_sma_crossover(mock_sma):
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("10.00"),
        price_history=[],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = SMACrossoverRule().evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.SMA_CROSSOVER
    assert sig.action == TradeAction.BUY


def test_check_rate_cut():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("10.00"),
        price_history=[],
        policy_rate=Decimal("0.35"),
        inflation_rate=0.33,
    )
    # rate - inflation = 0.02 < 0.03 -> rate cut signal
    sig = RateCutRule().evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.RATE_CUT


@patch("src.signals.rules.TechnicalIndicators.annualized_volatility", return_value=0.30)
def test_check_volatility(mock_vol):
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("10.00"),
        price_history=[],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )
    sig = VolatilityRule(threshold=0.25).evaluate(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.HIGH_VOLATILITY
    assert sig.action == TradeAction.SELL
