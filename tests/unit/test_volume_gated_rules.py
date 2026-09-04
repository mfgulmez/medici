from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.core.models import AssetType, PricePoint, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.rules import DipBuyRule, SMACrossoverRule


@pytest.mark.unit
@patch("src.signals.rules.TechnicalIndicators.atr", return_value=1.0)
def test_dip_buy_rule_volume_confirmation_gate(mock_atr):
    rule = DipBuyRule(atr_multiplier=2.0, atr_period=14)

    # 25 price points with baseline volume 1000
    base_history = [
        PricePoint(
            date=date(2026, 1, i + 1),
            price=Decimal("100.00"),
            high=Decimal("101.00"),
            low=Decimal("99.00"),
            volume=1000,
        )
        for i in range(24)
    ]

    # Case A: Confirmed volume on dip (volume = 1200 >= 800)
    confirmed_history = list(base_history) + [
        PricePoint(
            date=date(2026, 1, 25),
            price=Decimal("95.00"),
            high=Decimal("96.00"),
            low=Decimal("94.00"),
            volume=1200,
        )
    ]
    ctx_confirmed = SignalContext(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("95.00"),
        cost_basis=Decimal("100.00"),
        price_history=confirmed_history,
    )
    sig_confirmed = rule.evaluate(ctx_confirmed)
    assert sig_confirmed is not None
    assert sig_confirmed.action == TradeAction.BUY
    assert sig_confirmed.signal_type == SignalType.DIP_BUY
    assert "Volume unconfirmed" not in sig_confirmed.message
    base_confidence = sig_confirmed.confidence

    # Case B: Unconfirmed low volume on dip (volume = 300 < 800)
    unconfirmed_history = list(base_history) + [
        PricePoint(
            date=date(2026, 1, 25),
            price=Decimal("95.00"),
            high=Decimal("96.00"),
            low=Decimal("94.00"),
            volume=300,
        )
    ]
    ctx_unconfirmed = SignalContext(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("95.00"),
        cost_basis=Decimal("100.00"),
        price_history=unconfirmed_history,
    )
    sig_unconfirmed = rule.evaluate(ctx_unconfirmed)
    assert sig_unconfirmed is not None
    assert "Volume unconfirmed" in sig_unconfirmed.message
    # Confidence must be penalized by ~30%
    assert sig_unconfirmed.confidence == int(round(base_confidence * 0.70))


@pytest.mark.unit
@patch("src.signals.rules.TechnicalIndicators.sma_crossover", return_value="GOLDEN_CROSS")
def test_sma_crossover_rule_volume_confirmation_gate(mock_cross):
    rule = SMACrossoverRule(short_period=20, long_period=50)

    base_history = [
        PricePoint(
            date=date(2026, 1, i + 1),
            price=Decimal("100.00"),
            volume=1000,
        )
        for i in range(24)
    ]

    # Case A: Confirmed volume (1000 >= 80% of 1000)
    confirmed_history = list(base_history) + [
        PricePoint(date=date(2026, 1, 25), price=Decimal("105.00"), volume=1000)
    ]
    ctx_conf = SignalContext(
        asset_code="AKBNK",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("105.00"),
        price_history=confirmed_history,
    )
    sig_conf = rule.evaluate(ctx_conf)
    assert sig_conf is not None
    assert sig_conf.confidence == 60
    assert "Volume unconfirmed" not in sig_conf.message

    # Case B: Unconfirmed breakout volume (200 < 80% of 1000)
    unconfirmed_history = list(base_history) + [
        PricePoint(date=date(2026, 1, 25), price=Decimal("105.00"), volume=200)
    ]
    ctx_unconf = SignalContext(
        asset_code="AKBNK",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("105.00"),
        price_history=unconfirmed_history,
    )
    sig_unconf = rule.evaluate(ctx_unconf)
    assert sig_unconf is not None
    assert sig_unconf.confidence == 42  # 60 * 0.70
    assert "Volume unconfirmed" in sig_unconf.message
