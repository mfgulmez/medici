from decimal import Decimal

import pytest

from src.core.models import AssetType, SignalType, TradeAction
from src.signals.models import SignalContext
from src.signals.rules.fundamental_rule import (
    FundamentalValueRule,
    compute_sector_neutral_modified_z_score,
)


@pytest.mark.unit
def test_modified_z_score_calculation_and_winsorization():
    # Peer set with clear median and MAD
    # Values: [10, 20, 30, 40, 50]
    # Median = 30. Deviations: [20, 10, 0, 10, 20]. MAD = median([0, 10, 10, 20, 20]) = 10.
    peers = [10.0, 20.0, 30.0, 40.0, 50.0]

    # At median (30): Z = 0.6745 * (30 - 30) / 10 = 0.0
    z_med = compute_sector_neutral_modified_z_score(30.0, peers)
    assert pytest.approx(z_med, rel=1e-3) == 0.0

    # Above median (40): Z = 0.6745 * 10 / 10 = +0.6745
    z_above = compute_sector_neutral_modified_z_score(40.0, peers)
    assert pytest.approx(z_above, rel=1e-3) == 0.6745

    # Below median (20): Z = 0.6745 * -10 / 10 = -0.6745
    z_below = compute_sector_neutral_modified_z_score(20.0, peers)
    assert pytest.approx(z_below, rel=1e-3) == -0.6745

    # Extreme value: capped at +3.0 winsorization
    z_extreme_high = compute_sector_neutral_modified_z_score(1000.0, peers)
    assert z_extreme_high == 3.0

    # Extreme low: capped at -3.0 winsorization
    z_extreme_low = compute_sector_neutral_modified_z_score(-1000.0, peers)
    assert z_extreme_low == -3.0


@pytest.mark.unit
def test_fundamental_value_rule_buy_undervalued():
    # Target stock: P/E = 5.0 (E/P = 0.20), P/B = 0.80 (B/P = 1.25)
    # Sector peers: higher valuations / lower yields
    # Peers P/E: [10.0, 12.0, 15.0, 20.0] -> E/P: [0.10, 0.083, 0.067, 0.05]
    # Peers P/B: [1.5, 2.0, 2.5, 3.0] -> B/P: [0.67, 0.50, 0.40, 0.33]
    ctx = SignalContext(
        asset_code="GARAN",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("110.00"),
        pe_ratio=5.0,
        pb_ratio=0.80,
        sector="BANKING",
        sector_pe_peers=[5.0, 10.0, 12.0, 15.0, 20.0],
        sector_pb_peers=[0.80, 1.5, 2.0, 2.5, 3.0],
    )

    rule = FundamentalValueRule(min_composite_z=0.0)
    sig = rule.evaluate(ctx)

    assert sig is not None
    assert sig.signal_type == SignalType.FUNDAMENTAL_VALUE
    assert sig.action == TradeAction.BUY
    assert sig.confidence >= 50
    assert "Undervalued relative to sector peers" in sig.message
    assert "BANKING" in sig.message


@pytest.mark.unit
def test_fundamental_value_rule_overvalued_suppressed():
    # Target stock: expensive P/E = 40.0 (E/P = 0.025), P/B = 10.0
    # Sector peers: P/E [10, 15, 20], P/B [2, 3, 4]
    ctx = SignalContext(
        asset_code="TECH",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("250.00"),
        pe_ratio=40.0,
        pb_ratio=10.0,
        sector="TECHNOLOGY",
        sector_pe_peers=[10.0, 15.0, 20.0, 40.0],
        sector_pb_peers=[2.0, 3.0, 4.0, 10.0],
    )

    rule = FundamentalValueRule(min_composite_z=0.0)
    sig = rule.evaluate(ctx)
    assert sig is None


@pytest.mark.unit
def test_fundamental_value_rule_no_fundamentals():
    ctx = SignalContext(
        asset_code="XYZ",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("50.00"),
    )
    rule = FundamentalValueRule()
    assert rule.evaluate(ctx) is None
