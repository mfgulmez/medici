from datetime import date, timedelta
from decimal import Decimal

import pytest

from src.backtest.universe_screener import UniverseScreener


class MockDataLoaderForScreener:

    def __init__(self):
        self.series: dict[str, dict[date, Decimal]] = {}

    def get_price(self, asset_code: str, as_of_date: date) -> Decimal | None:
        if asset_code in self.series:
            return self.series[asset_code].get(as_of_date)
        return None


@pytest.mark.unit
def test_universe_screener_momentum_ranking():
    loader = MockDataLoaderForScreener()
    as_of = date(2025, 6, 1)

    # Populate 90 days of history for 4 assets
    # Asset A: +50% gain
    # Asset B: +20% gain
    # Asset C: -10% loss
    # Asset D: Insufficient history (only 10 days) -> should be excluded by 60-day filter
    loader.series["A"] = {}
    loader.series["B"] = {}
    loader.series["C"] = {}
    loader.series["D"] = {}

    for i in range(90, -1, -1):
        d = as_of - timedelta(days=i)
        loader.series["A"][d] = Decimal(str(100.0 + (90 - i) * 0.55))  # ~100 -> 150
        loader.series["B"][d] = Decimal(str(100.0 + (90 - i) * 0.22))  # ~100 -> 120
        loader.series["C"][d] = Decimal(str(100.0 - (90 - i) * 0.11))  # ~100 -> 90

    for i in range(10, -1, -1):
        d = as_of - timedelta(days=i)
        loader.series["D"][d] = Decimal("100.0")

    screener = UniverseScreener(data_loader=loader)
    ranked = screener.rank_assets(
        candidate_assets=["A", "B", "C", "D"],
        as_of_date=as_of,
        lookback_days=90,
        metric="momentum",
        top_k=2,
    )

    assert ranked == ["A", "B"]
    assert "D" not in ranked  # Excluded due to min_history_days


@pytest.mark.unit
def test_universe_screener_hysteresis_buffer():
    loader = MockDataLoaderForScreener()
    as_of = date(2025, 6, 1)

    # Create 8 assets with known scores (1st to 8th)
    assets = ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]
    for idx, sym in enumerate(assets):
        loader.series[sym] = {}
        for i in range(90, -1, -1):
            d = as_of - timedelta(days=i)
            # Higher slope for lower index
            slope = (10 - idx) * 0.2
            loader.series[sym][d] = Decimal(str(100.0 + (90 - i) * slope))

    screener = UniverseScreener(data_loader=loader)

    # Currently holding F1, F2, F3, F4, F6 (where F6 is rank 6)
    # Top K = 5, Buffer B = 2 -> Retention cutoff is rank 7 (K+B).
    # Since F6 is rank 6 <= 7, it is retained.
    selected = screener.select_with_hysteresis(
        candidate_assets=assets,
        current_holdings=["F1", "F2", "F3", "F4", "F6"],
        as_of_date=as_of,
        top_k=5,
        buffer_b=2,
        metric="momentum",
    )

    assert len(selected) == 5
    assert "F6" in selected  # Protected by hysteresis buffer
    assert "F7" not in selected
    assert "F8" not in selected
