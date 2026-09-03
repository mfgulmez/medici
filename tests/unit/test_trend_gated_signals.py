from datetime import date, timedelta
from decimal import Decimal

from src.core.models import AssetType, PricePoint, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.rules import DipBuyRule, StrategyRules


def test_strategy_rules_trend_parameters():
    rules = StrategyRules(
        enable_trend_filter=True,
        sma_short=50,
        sma_long=200,
        profit_take_ratio=0.50,
        enable_trailing_stop=True,
        trailing_stop_atr_multiplier=2.5,
        cooldown_days=3,
        min_holding_bars=2,
    )
    assert rules.enable_trend_filter is True
    assert rules.sma_short == 50
    assert rules.sma_long == 200
    assert rules.profit_take_ratio == 0.50
    assert rules.enable_trailing_stop is True
    assert rules.trailing_stop_atr_multiplier == 2.5
    assert rules.cooldown_days == 3
    assert rules.min_holding_bars == 2

    tunable = rules.get_tunable_params()
    assert "enable_trend_filter" in tunable
    assert "sma_short" in tunable
    assert "sma_long" in tunable
    assert "profit_take_ratio" in tunable
    assert "enable_trailing_stop" in tunable
    assert "trailing_stop_atr_multiplier" in tunable
    assert "cooldown_days" in tunable


def test_dip_buy_rule_unseasoned_ipo_seasoning_gate():
    """Assets with < 50 bars fail closed (return None)."""
    rule = DipBuyRule(
        atr_multiplier=2.0,
        atr_period=14,
        enable_trend_filter=True,
        sma_long=200,
        sma_short=50,
    )

    # 30 days of prices (fewer than 50 bars)
    history = [
        PricePoint(
            date=date(2023, 1, 1) + timedelta(days=i), price=Decimal(str(100 - i * 0.5))
        )
        for i in range(30)
    ]
    ctx = SignalContext(
        asset_code="ASTOR",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("85.0"),
        cost_basis=Decimal("0.0"),
        price_history=history,
    )
    sig = rule.evaluate(ctx)
    assert sig is None, "Should fail-closed on unseasoned asset (< 50 bars)"


def test_dip_buy_rule_suppresses_signals_in_bear_downtrend():
    """In a structural downtrend (Price < SMA200), dip-buy signals must be suppressed."""
    rule = DipBuyRule(
        atr_multiplier=1.5,
        atr_period=14,
        enable_trend_filter=True,
        sma_long=200,
        sma_short=50,
    )

    # 220 bars declining from 200 down to 80
    history = []
    base_price = 200.0
    for i in range(220):
        # Steeper decline in recent 30 bars
        if i > 190:
            base_price -= 2.0
        else:
            base_price -= 0.4
        p = Decimal(str(round(base_price, 2)))
        history.append(PricePoint(date=date(2023, 1, 1) + timedelta(days=i), price=p))

    curr_price = history[-1].price
    ctx = SignalContext(
        asset_code="HEKTS",
        asset_type=AssetType.EQUITY,
        current_price=curr_price,
        cost_basis=Decimal("0.0"),
        price_history=history,
    )
    sig = rule.evaluate(ctx)
    assert sig is None, "Dip buy signal must be suppressed when Price < SMA200"


def test_dip_buy_rule_allows_signals_in_bull_uptrend():
    """In a structural uptrend (Price >= SMA200) with an oversold dip, dip-buy signal must trigger."""
    rule = DipBuyRule(
        atr_multiplier=1.0,
        atr_period=14,
        enable_trend_filter=True,
        sma_long=200,
        sma_short=50,
    )

    # 220 bars rising from 50 up to 150, with a dip at the end (from 160 to 145)
    history = []
    base_price = 50.0
    for i in range(215):
        base_price += 0.5
        p = Decimal(str(round(base_price, 2)))
        history.append(PricePoint(date=date(2023, 1, 1) + timedelta(days=i), price=p))

    # Add 5 dipping bars
    for i in range(5):
        base_price -= 3.0
        p = Decimal(str(round(base_price, 2)))
        history.append(
            PricePoint(date=date(2023, 1, 1) + timedelta(days=215 + i), price=p)
        )

    curr_price = history[-1].price
    ctx = SignalContext(
        asset_code="FROTO",
        asset_type=AssetType.EQUITY,
        current_price=curr_price,
        cost_basis=Decimal("0.0"),
        price_history=history,
    )
    sig = rule.evaluate(ctx)
    assert sig is not None, (
        "Dip buy signal should trigger when Price >= SMA200 and dip occurs"
    )
    assert sig.signal_type == SignalType.DIP_BUY
    assert sig.action == TradeAction.BUY


def test_dip_buy_rule_adaptive_proxy_for_intermediate_history():
    """When history is between 50 and 200 bars, uses SMA50 as adaptive trend proxy."""
    rule = DipBuyRule(
        atr_multiplier=1.0,
        atr_period=14,
        enable_trend_filter=True,
        sma_long=200,
        sma_short=50,
    )

    # 100 bars rising from 50 to 100, then dipping to 95
    history = []
    base_price = 50.0
    for i in range(95):
        base_price += 0.5
        p = Decimal(str(round(base_price, 2)))
        history.append(PricePoint(date=date(2023, 1, 1) + timedelta(days=i), price=p))

    for i in range(5):
        base_price -= 2.0
        p = Decimal(str(round(base_price, 2)))
        history.append(
            PricePoint(date=date(2023, 1, 1) + timedelta(days=95 + i), price=p)
        )

    curr_price = history[-1].price
    ctx = SignalContext(
        asset_code="ASTOR",
        asset_type=AssetType.EQUITY,
        current_price=curr_price,
        cost_basis=Decimal("0.0"),
        price_history=history,
    )
    sig = rule.evaluate(ctx)
    assert sig is not None, (
        "Adaptive proxy (SMA50) should allow dip buy on upward trending 100-bar asset"
    )
