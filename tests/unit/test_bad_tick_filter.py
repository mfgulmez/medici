from datetime import date, timedelta
from decimal import Decimal

from src.core.models import (
    AnomalyResolution,
    AnomalyType,
    AssetType,
    PricePoint,
)
from src.market.bad_tick_filter import (
    BadTickFilter,
    ModifiedZScoreCalculator,
)


def test_modified_zscore_calculator_math():
    """Verify Modified Z-Score calculation using Rolling MAD."""
    calc = ModifiedZScoreCalculator(window_size=10)

    # 10 identical returns -> MAD is 0 -> falls back to prior MAD
    returns = [0.001] * 10
    z = calc.compute_z_score(
        current_return=0.05,
        recent_returns=returns,
        asset_type=AssetType.MONEY_MARKET,
    )
    # 0.05 return on Money Market should yield a high Modified Z-Score
    assert z > 5.0


def test_physical_invariance_and_statutory_bist_bounds():
    """Verify non-positive prices and BIST statutory +-10.5% limit violations are caught."""
    filter_engine = BadTickFilter()

    # AC-1: Non-positive price
    p1 = PricePoint(date=date(2023, 1, 2), price=Decimal("0.0"))
    p2 = PricePoint(date=date(2023, 1, 3), price=Decimal("-10.0"))

    _, anomalies = filter_engine.clean_series(
        asset_code="TRY_CASH",
        asset_type=AssetType.CASH,
        series=[p1, p2],
    )
    assert len(anomalies) == 2
    assert all(a.anomaly_type == AnomalyType.STATUTORY_VIOLATION for a in anomalies)

    # AC-2: BIST +35% single day price surge (impossible in spot BIST without split)
    p_bist_1 = PricePoint(date=date(2023, 1, 2), price=Decimal("100.0"))
    p_bist_2 = PricePoint(date=date(2023, 1, 3), price=Decimal("135.0"))
    p_bist_3 = PricePoint(date=date(2023, 1, 4), price=Decimal("101.0"))

    cleaned, bist_anoms = filter_engine.clean_series(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        series=[p_bist_1, p_bist_2, p_bist_3],
    )
    assert len(bist_anoms) == 1
    assert bist_anoms[0].anomaly_type == AnomalyType.SINGLE_DAY_SPIKE
    assert bist_anoms[0].imputed_price == Decimal("100.0")
    assert cleaned[1].price == Decimal("100.0")


def test_single_day_gold_holiday_spike_forward_fill():
    """Verify synthetic single-day drop on GLD (1100 -> 0.117 -> 1105) is forward-filled."""
    filter_engine = BadTickFilter()

    base_date = date(2023, 1, 2)
    series = [
        PricePoint(date=base_date, price=Decimal("1100.0")),
        PricePoint(
            date=base_date + timedelta(days=1), price=Decimal("0.1175")
        ),  # US Holiday glitch
        PricePoint(date=base_date + timedelta(days=2), price=Decimal("1105.0")),
    ]

    cleaned, anomalies = filter_engine.clean_series(
        asset_code="GLD",
        asset_type=AssetType.GOLD,
        series=series,
    )

    assert len(anomalies) == 1
    assert anomalies[0].anomaly_type == AnomalyType.SINGLE_DAY_SPIKE
    assert anomalies[0].resolution == AnomalyResolution.AUTO_CORRECTED
    assert anomalies[0].raw_price == Decimal("0.1175")
    assert anomalies[0].imputed_price == Decimal("1100.0")

    # Cleaned series continuity
    assert cleaned[0].price == Decimal("1100.0")
    assert cleaned[1].price == Decimal("1100.0")
    assert cleaned[2].price == Decimal("1105.0")


def test_unrecorded_fund_split_detection():
    """Verify a 10,000:1 structural step drop without reversion is flagged as UNRECORDED_SPLIT."""
    filter_engine = BadTickFilter()

    base_date = date(2025, 1, 17)
    series = [
        PricePoint(date=base_date, price=Decimal("1070.0")),
        PricePoint(
            date=base_date + timedelta(days=3), price=Decimal("0.1088")
        ),  # Split on 2025-01-20
        PricePoint(
            date=base_date + timedelta(days=4), price=Decimal("0.1092")
        ),  # Remains at ~0.10 scale
    ]

    cleaned, anomalies = filter_engine.clean_series(
        asset_code="TI3",
        asset_type=AssetType.TEFAS_FUND,
        series=series,
    )

    assert len(anomalies) == 1
    assert anomalies[0].anomaly_type == AnomalyType.UNRECORDED_SPLIT
    assert anomalies[0].resolution == AnomalyResolution.CONFIRMED_SPLIT
    # The price is NOT forward-filled to 1070 because it's a real split
    assert cleaned[1].price == Decimal("0.1088")


def test_consecutive_multi_day_error_run_limit():
    """Verify that > 5 consecutive bad ticks trigger FEED_HALTED."""
    filter_engine = BadTickFilter(max_consecutive_errors=5)

    base_date = date(2023, 1, 2)
    # 1 normal price, followed by 6 zero ticks
    series = [PricePoint(date=base_date, price=Decimal("100.0"))]
    for i in range(1, 7):
        series.append(
            PricePoint(date=base_date + timedelta(days=i), price=Decimal("0.0"))
        )

    cleaned, anomalies = filter_engine.clean_series(
        asset_code="TEST",
        asset_type=AssetType.TEFAS_FUND,
        series=series,
    )

    halted_anomalies = [
        a for a in anomalies if a.resolution == AnomalyResolution.FEED_HALTED
    ]
    assert len(halted_anomalies) >= 1


def test_streaming_tick_quarantine():
    """Verify single-day streaming tick validation flags anomalies into QUARANTINED state."""
    filter_engine = BadTickFilter()

    history = [
        PricePoint(date=date(2023, 1, 2), price=Decimal("100.0")),
        PricePoint(date=date(2023, 1, 3), price=Decimal("100.2")),
    ]

    # Valid tick
    p_eff, anom = filter_engine.validate_streaming_tick(
        asset_code="IPB",
        asset_type=AssetType.MONEY_MARKET,
        tick_date=date(2023, 1, 4),
        raw_price=Decimal("100.4"),
        recent_history=history,
    )
    assert p_eff == Decimal("100.4")
    assert anom is None

    # Catastrophic +50% tick on Money Market Fund (Decimal shift glitch: 150.0 instead of 100.5)
    p_eff_bad, anom_bad = filter_engine.validate_streaming_tick(
        asset_code="IPB",
        asset_type=AssetType.MONEY_MARKET,
        tick_date=date(2023, 1, 5),
        raw_price=Decimal("150.0"),
        recent_history=history,
    )
    assert p_eff_bad == Decimal("100.2")  # Provisionally forward-filled
    assert anom_bad is not None
    assert anom_bad.resolution == AnomalyResolution.QUARANTINED
