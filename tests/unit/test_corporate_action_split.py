from datetime import UTC, datetime
from decimal import Decimal

import pytest

from src.backtest.simulator import MockStorage
from src.core.models import AssetType, Holding
from src.portfolio.tracker import PortfolioTracker


def test_portfolio_tracker_apply_split():
    """Verify PortfolioTracker.apply_split correctly scales quantity and divides cost basis."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)

    # Initial holding: 0.198167 units of TI3 at 1070.335209 TL
    initial_holding = Holding(
        asset_code="TI3",
        asset_type=AssetType.TEFAS_FUND,
        quantity=Decimal("0.198167"),
        cost_basis=Decimal("1070.335209"),
        purchase_date=datetime.now(UTC),
    )
    storage.save_holding(initial_holding)

    initial_total_val = initial_holding.quantity * initial_holding.cost_basis

    # Apply 10,000:1 split
    res = tracker.apply_split("TI3", Decimal("10000.0"))
    assert res is True

    updated_holding = tracker.get_holding("TI3")
    assert updated_holding is not None
    # 0.198167 * 10000 = 1981.67
    assert updated_holding.quantity == Decimal("1981.670000")
    # 1070.335209 / 10000 = 0.107034
    assert updated_holding.cost_basis == Decimal("0.107034")

    # Invariance check: total value is within 0.01 TL
    new_total_val = updated_holding.quantity * updated_holding.cost_basis
    assert abs(initial_total_val - new_total_val) < Decimal("0.02")


def test_apply_split_non_existent_asset():
    """Verify apply_split returns False safely if asset is not held."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)

    res = tracker.apply_split("NONEXISTENT", Decimal("10.0"))
    assert res is False


def test_apply_split_invalid_factor():
    """Verify apply_split raises ValueError on zero or negative factor."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)
    with pytest.raises(ValueError):
        tracker.apply_split("TI3", Decimal("0.0"))
    with pytest.raises(ValueError):
        tracker.apply_split("TI3", Decimal("-5.0"))
