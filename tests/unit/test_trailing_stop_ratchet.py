from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.core.models import AssetType, PricePoint, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.rules.stop_loss_rule import TrailingStopLossRule


@pytest.mark.unit
@patch("src.signals.rules.stop_loss_rule.TechnicalIndicators.atr", return_value=0.0)
def test_monotonic_ratchet_trailing_stop_invariance(mock_atr):
    rule = TrailingStopLossRule(fixed_pct=0.08, atr_multiplier=0.0)
    asset = "THYAO"

    history = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("100.00")),
    ]

    # Day 1: Position opened at 100.00. Current price = 100.00.
    # Stop = 100 - (100 * 0.08) = 92.00
    ctx1 = SignalContext(
        asset_code=asset,
        asset_type=AssetType.EQUITY,
        current_price=Decimal("100.00"),
        cost_basis=Decimal("100.00"),
        price_history=history,
    )
    sig1 = rule.evaluate(ctx1)
    assert sig1 is None
    assert rule.peak_prices[asset] == Decimal("100.00")
    assert rule.stop_prices[asset] == Decimal("92.00")

    # Day 2: Price surges to 120.00 (New Peak).
    # Stop ratchets up to: 120 - (120 * 0.08) = 110.40
    ctx2 = SignalContext(
        asset_code=asset,
        asset_type=AssetType.EQUITY,
        current_price=Decimal("120.00"),
        cost_basis=Decimal("100.00"),
        price_history=history,
    )
    sig2 = rule.evaluate(ctx2)
    assert sig2 is None
    assert rule.peak_prices[asset] == Decimal("120.00")
    assert rule.stop_prices[asset] == Decimal("110.40")

    # Day 3: Price pulls back to 115.00.
    # Monotonic Invariance: Peak remains 120.00, stop NEVER declines below 110.40!
    ctx3 = SignalContext(
        asset_code=asset,
        asset_type=AssetType.EQUITY,
        current_price=Decimal("115.00"),
        cost_basis=Decimal("100.00"),
        price_history=history,
    )
    sig3 = rule.evaluate(ctx3)
    assert sig3 is None
    assert rule.peak_prices[asset] == Decimal("120.00")
    assert rule.stop_prices[asset] == Decimal("110.40")

    # Day 4: Price rallies to 130.00 (New High).
    # Stop ratchets upward to: 130 - (130 * 0.08) = 119.60
    ctx4 = SignalContext(
        asset_code=asset,
        asset_type=AssetType.EQUITY,
        current_price=Decimal("130.00"),
        cost_basis=Decimal("100.00"),
        price_history=history,
    )
    sig4 = rule.evaluate(ctx4)
    assert sig4 is None
    assert rule.peak_prices[asset] == Decimal("130.00")
    assert rule.stop_prices[asset] == Decimal("119.60")

    # Day 5: Severe crash to 118.00.
    # 118.00 is below the ratcheted stop of 119.60! Emergency exit triggered!
    ctx5 = SignalContext(
        asset_code=asset,
        asset_type=AssetType.EQUITY,
        current_price=Decimal("118.00"),
        cost_basis=Decimal("100.00"),
        price_history=history,
    )
    sig5 = rule.evaluate(ctx5)
    assert sig5 is not None
    assert sig5.signal_type == SignalType.STOP_LOSS
    assert sig5.action == TradeAction.SELL
    assert "dropped below stop price 119.60" in sig5.message

    # Day 6: Position closed (cost_basis = 0). Memory is cleared.
    ctx6 = SignalContext(
        asset_code=asset,
        asset_type=AssetType.EQUITY,
        current_price=Decimal("110.00"),
        cost_basis=Decimal("0.00"),
        price_history=history,
    )
    sig6 = rule.evaluate(ctx6)
    assert sig6 is None
    assert asset not in rule.peak_prices
    assert asset not in rule.stop_prices
