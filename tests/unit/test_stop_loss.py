from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

from src.core.models import AssetType, PricePoint, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.rules.stop_loss_rule import (
    PortfolioDrawdownRule,
    TimeBasedStopRule,
    TrailingStopLossRule,
)


@patch("src.signals.rules.stop_loss_rule.TechnicalIndicators.atr", return_value=1.0)
def test_trailing_stop_loss_triggered_atr(mock_atr):
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # Cost basis = 10.0. ATR = 1.0, multiplier = 2.0 -> atr_stop = 2.0.
    # Fixed = 10.0 * 0.08 = 0.8. stop_distance = max(2.0, 0.8) = 2.0.
    # stop_price = 10.0 - 2.0 = 8.0.
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("7.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
    )

    rule = TrailingStopLossRule(atr_multiplier=2.0, fixed_pct=0.08)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.STOP_LOSS
    assert sig.action == TradeAction.SELL
    assert "dropped below stop price 8.0" in sig.message


@patch("src.signals.rules.stop_loss_rule.TechnicalIndicators.atr", return_value=0.2)
def test_trailing_stop_loss_triggered_fixed(mock_atr):
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # Cost basis = 10.0. ATR = 0.2, multiplier = 2.0 -> atr_stop = 0.4.
    # Fixed = 10.0 * 0.10 = 1.0. stop_distance = max(0.4, 1.0) = 1.0.
    # stop_price = 10.0 - 1.0 = 9.0.
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("8.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
    )

    rule = TrailingStopLossRule(atr_multiplier=2.0, fixed_pct=0.10)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.STOP_LOSS
    assert sig.action == TradeAction.SELL
    assert "dropped below stop price 9.0" in sig.message


@patch("src.signals.rules.stop_loss_rule.TechnicalIndicators.atr", return_value=1.0)
def test_trailing_stop_loss_unowned(mock_atr):
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("7.50"),
        cost_basis=Decimal("0.00"),
        price_history=history,
    )

    rule = TrailingStopLossRule()
    sig = rule.evaluate(ctx)

    assert sig is None


@patch("src.signals.rules.stop_loss_rule.TechnicalIndicators.atr", return_value=1.0)
def test_trailing_stop_loss_not_triggered(mock_atr):
    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.00")),
    ]
    # stop_price = 8.0
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("8.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
    )

    rule = TrailingStopLossRule(atr_multiplier=2.0)
    sig = rule.evaluate(ctx)

    assert sig is None


def test_portfolio_drawdown_rule_triggered():
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        portfolio_drawdown=0.20,
    )
    rule = PortfolioDrawdownRule(max_drawdown_pct=0.15)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.HIGH_VOLATILITY
    assert sig.action == TradeAction.SELL
    assert "exceeds maximum allowed 15.00%" in sig.message


def test_portfolio_drawdown_rule_not_equity():
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        current_price=Decimal("10.00"),
        portfolio_drawdown=0.20,
    )
    rule = PortfolioDrawdownRule(max_drawdown_pct=0.15)
    sig = rule.evaluate(ctx)

    assert sig is None


def test_portfolio_drawdown_rule_not_triggered():
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        portfolio_drawdown=0.10,
    )
    rule = PortfolioDrawdownRule(max_drawdown_pct=0.15)
    sig = rule.evaluate(ctx)

    assert sig is None


def test_time_based_stop_rule_triggered():
    old_date = date(2026, 1, 1)
    current_date = date(2026, 3, 15)  # 73 days later
    history = [
        PricePoint(date=old_date, price=Decimal("10.00")),
        PricePoint(date=current_date, price=Decimal("9.50")),
    ]
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("9.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
    )

    rule = TimeBasedStopRule(max_holding_days=60, min_return_pct=0.0)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.TIME_EXIT
    assert sig.action == TradeAction.SELL


def test_time_based_stop_rule_not_triggered_young():
    old_date = date(2026, 1, 1)
    current_date = date(2026, 1, 30)  # 29 days later
    history = [
        PricePoint(date=old_date, price=Decimal("10.00")),
        PricePoint(date=current_date, price=Decimal("9.50")),
    ]
    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("9.50"),
        cost_basis=Decimal("10.00"),
        price_history=history,
    )

    rule = TimeBasedStopRule(max_holding_days=60, min_return_pct=0.0)
    sig = rule.evaluate(ctx)

    assert sig is None

