from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch

from src.core.models import (
    AssetType,
    KAPDisclosure,
    PricePoint,
    SignalType,
    TradeAction,
)
from src.signals.models import SignalContext
from src.signals.rules import (
    CeilingBreakRule,
    DipBuyRule,
    ProfitTakeRule,
    RateCutRule,
    RSIRule,
    SMACrossoverRule,
    StrategyRules,
    VolatilityRule,
    check_kap_alert,
)


@patch("src.signals.rules.TechnicalIndicators.atr", return_value=1.0)
def test_check_dip_buy_triggered(mock_atr):
    StrategyRules(dip_buy_atr_multiplier=2.0)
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
    StrategyRules(dip_buy_atr_multiplier=2.0)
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
    StrategyRules(dip_buy_atr_multiplier=2.0)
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
    StrategyRules(profit_take_atr_multiplier=3.0)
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
    StrategyRules(rsi_oversold=30, rsi_overbought=70)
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
    StrategyRules()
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
    StrategyRules()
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
    StrategyRules()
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
    StrategyRules()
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
    StrategyRules()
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


@patch("src.signals.rules.bollinger_rule.TechnicalIndicators.bollinger_bands")
def test_bollinger_rule_buy_and_sell(mock_bb):
    from src.signals.rules.bollinger_rule import BollingerRule

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("10.00"),
        price_history=[PricePoint(date=date(2026, 1, 1), price=Decimal("10.00"))],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    # Buy when percent_b < 0
    mock_bb.return_value = {
        "percent_b": -0.1,
        "bandwidth": 0.03,
        "lower": 10.5,
        "upper": 12.0,
    }
    rule = BollingerRule()
    sig = rule.evaluate(ctx)
    assert sig is not None
    assert sig.action == TradeAction.BUY

    # Sell when percent_b > 1
    mock_bb.return_value = {
        "percent_b": 1.2,
        "bandwidth": 0.05,
        "lower": 8.0,
        "upper": 9.5,
    }
    sig_sell = rule.evaluate(ctx)
    assert sig_sell is not None
    assert sig_sell.action == TradeAction.SELL

    # None when percent_b in [0, 1]
    mock_bb.return_value = {
        "percent_b": 0.5,
        "bandwidth": 0.05,
        "lower": 8.0,
        "upper": 12.0,
    }
    assert rule.evaluate(ctx) is None


@patch("src.signals.rules.macd_rule.TechnicalIndicators.macd")
def test_macd_rule_buy_and_sell(mock_macd):
    from src.signals.rules.macd_rule import MACDRule

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("10.00"),
        price_history=[PricePoint(date=date(2026, 1, 1), price=Decimal("10.00"))],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    # Bullish crossover
    mock_macd.return_value = {
        "crossover": "BULLISH",
        "histogram": 0.5,
        "macd": 1.2,
        "signal": 0.7,
    }
    rule = MACDRule()
    sig = rule.evaluate(ctx)
    assert sig is not None
    assert sig.action == TradeAction.BUY

    # Bearish crossover
    mock_macd.return_value = {
        "crossover": "BEARISH",
        "histogram": -0.5,
        "macd": 0.7,
        "signal": 1.2,
    }
    sig_sell = rule.evaluate(ctx)
    assert sig_sell is not None
    assert sig_sell.action == TradeAction.SELL

    # Neutral
    mock_macd.return_value = {
        "crossover": "NONE",
        "histogram": 0.0,
        "macd": 1.0,
        "signal": 1.0,
    }
    assert rule.evaluate(ctx) is None
