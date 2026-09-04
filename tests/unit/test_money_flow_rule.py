from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.core.models import AssetType, PricePoint, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.rules.money_flow_rule import MoneyFlowRule


@pytest.mark.unit
@patch("src.signals.rules.money_flow_rule.TechnicalIndicators.mfi")
@patch("src.signals.rules.money_flow_rule.TechnicalIndicators.obv")
def test_money_flow_rule_buy_trigger(mock_obv, mock_mfi):
    mock_mfi.return_value = 15.0  # < 20 (oversold)
    # OBV series rising over the last 5 bars:
    mock_obv.return_value = [100.0, 110.0, 120.0, 130.0, 140.0, 160.0]

    history = [
        PricePoint(
            date=date(2026, 1, i + 1),
            price=Decimal("50.0"),
            high=Decimal("51.0"),
            low=Decimal("49.0"),
            volume=5000,
        )
        for i in range(20)
    ]

    ctx = SignalContext(
        asset_code="ASELS",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("50.0"),
        price_history=history,
    )

    rule = MoneyFlowRule(mfi_period=14, mfi_oversold=20.0, obv_slope_period=5)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.MONEY_FLOW
    assert sig.action == TradeAction.BUY
    assert sig.confidence == 75
    assert "oversold" in sig.message
    assert "OBV accumulation" in sig.message


@pytest.mark.unit
@patch("src.signals.rules.money_flow_rule.TechnicalIndicators.mfi")
@patch("src.signals.rules.money_flow_rule.TechnicalIndicators.obv")
def test_money_flow_rule_sell_trigger(mock_obv, mock_mfi):
    mock_mfi.return_value = 85.0  # > 80 (overbought)
    # OBV series declining over the last 5 bars:
    mock_obv.return_value = [200.0, 190.0, 180.0, 170.0, 160.0, 140.0]

    history = [
        PricePoint(
            date=date(2026, 1, i + 1),
            price=Decimal("120.0"),
            high=Decimal("122.0"),
            low=Decimal("119.0"),
            volume=5000,
        )
        for i in range(20)
    ]

    ctx = SignalContext(
        asset_code="ASELS",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("120.0"),
        price_history=history,
    )

    rule = MoneyFlowRule(mfi_period=14, mfi_overbought=80.0, obv_slope_period=5)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.MONEY_FLOW
    assert sig.action == TradeAction.SELL
    assert sig.confidence == 75
    assert "overbought" in sig.message
    assert "OBV distribution" in sig.message


@pytest.mark.unit
@patch("src.signals.rules.money_flow_rule.TechnicalIndicators.mfi")
@patch("src.signals.rules.money_flow_rule.TechnicalIndicators.obv")
def test_money_flow_rule_divergence_unconfirmed(mock_obv, mock_mfi):
    # Oversold MFI but OBV is also falling (no absorption/accumulation) -> No buy signal
    mock_mfi.return_value = 15.0
    mock_obv.return_value = [200.0, 180.0, 170.0, 160.0, 150.0, 140.0]

    history = [
        PricePoint(
            date=date(2026, 1, i + 1),
            price=Decimal("50.0"),
            high=Decimal("51.0"),
            low=Decimal("49.0"),
            volume=5000,
        )
        for i in range(20)
    ]
    ctx = SignalContext(
        asset_code="ASELS",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("50.0"),
        price_history=history,
    )

    rule = MoneyFlowRule(mfi_period=14, mfi_oversold=20.0, obv_slope_period=5)
    assert rule.evaluate(ctx) is None
