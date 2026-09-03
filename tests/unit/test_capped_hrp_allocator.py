import pytest

from src.portfolio.allocator import PortfolioAllocator


@pytest.mark.unit
def test_capped_hrp_single_asset_limit():
    """Verify that capped_hrp redistributes excess weights so no asset exceeds max_weight (e.g. 25%)."""
    allocator = PortfolioAllocator()

    # Raw weights where one asset has 60%
    raw_weights = {
        "THYAO": 0.60,
        "AKBNK": 0.20,
        "GARAN": 0.10,
        "TUPRS": 0.10,
    }

    capped = allocator.cap_weights(raw_weights, max_weight=0.25)
    assert len(capped) == 4
    for sym, w in capped.items():
        assert w <= 0.250001
    assert pytest.approx(sum(capped.values()), rel=1e-3) == 1.0


@pytest.mark.unit
def test_allocate_core_satellite_hrp():
    """Verify Core-Satellite budget split (e.g. 65% Core, 35% Satellite) with Capped HRP."""
    allocator = PortfolioAllocator()

    core_assets = ["TIV", "USD", "GLD", "TI3"]
    satellite_assets = ["THYAO", "AKBNK", "FROTO"]

    # Mock covariance returns or inverse vol weights
    core_weights = {a: 0.25 for a in core_assets}
    sat_weights = {a: 0.333 for a in satellite_assets}

    combined = allocator.allocate_core_satellite(
        core_weights=core_weights,
        satellite_weights=sat_weights,
        core_budget_pct=0.65,
        satellite_budget_pct=0.35,
        max_asset_weight=0.25,
    )

    assert pytest.approx(sum(combined.values()), rel=1e-3) == 1.0
    for sym, w in combined.items():
        assert w <= 0.250001
        assert w > 0.0

    core_sum = sum(combined[a] for a in core_assets)
    sat_sum = sum(combined[a] for a in satellite_assets)
    assert 0.60 <= core_sum <= 0.70
    assert 0.30 <= sat_sum <= 0.40
