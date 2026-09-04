from decimal import Decimal

import pytest

from src.core.exceptions import ValidationError
from src.signals.indicators import TechnicalIndicators


@pytest.mark.unit
def test_vwap_known_calculation():
    # Bar 0: P=10, H=12, L=8 -> Typ = 10, V=100 -> PV = 1000
    # Bar 1: P=20, H=22, L=18 -> Typ = 20, V=300 -> PV = 6000
    # Total PV = 7000, Total V = 400 -> VWAP = 17.50
    prices = [10.0, 20.0]
    highs = [12.0, 22.0]
    lows = [8.0, 18.0]
    volumes = [100.0, 300.0]

    vwap = TechnicalIndicators.vwap(prices, highs, lows, volumes)
    assert pytest.approx(vwap, rel=1e-4) == 17.50

    # Also test Decimal compatibility
    p_dec = [Decimal(str(x)) for x in prices]
    h_dec = [Decimal(str(x)) for x in highs]
    l_dec = [Decimal(str(x)) for x in lows]
    v_dec = [Decimal(str(x)) for x in volumes]
    vwap_dec = TechnicalIndicators.vwap(p_dec, h_dec, l_dec, v_dec)
    assert pytest.approx(vwap_dec, rel=1e-4) == 17.50


@pytest.mark.unit
def test_vwap_validation_and_zero_volume_edge_cases():
    with pytest.raises(ValidationError):
        TechnicalIndicators.vwap([], [], [], [])

    with pytest.raises(ValidationError):
        TechnicalIndicators.vwap([10.0], [12.0], [8.0], [100.0, 200.0])

    # Zero volume falls back to average typical price
    prices = [10.0, 20.0]
    highs = [10.0, 20.0]
    lows = [10.0, 20.0]
    volumes = [0.0, 0.0]
    vwap = TechnicalIndicators.vwap(prices, highs, lows, volumes)
    assert pytest.approx(vwap, rel=1e-4) == 15.0


@pytest.mark.unit
def test_obv_known_calculation():
    # Bar 0: P=10, V=100 -> OBV = 100
    # Bar 1: P=12, V=150 (up) -> OBV = 250
    # Bar 2: P=11, V=50 (down) -> OBV = 200
    # Bar 3: P=11, V=80 (equal) -> OBV = 200
    # Bar 4: P=13, V=200 (up) -> OBV = 400
    prices = [10.0, 12.0, 11.0, 11.0, 13.0]
    volumes = [100.0, 150.0, 50.0, 80.0, 200.0]

    obv = TechnicalIndicators.obv(prices, volumes)
    assert obv == [100.0, 250.0, 200.0, 200.0, 400.0]

    assert TechnicalIndicators.obv([], []) == []

    with pytest.raises(ValidationError):
        TechnicalIndicators.obv([10.0, 12.0], [100.0])


@pytest.mark.unit
def test_mfi_calculation_and_bounds():
    # 20 bars of consecutive higher highs, higher lows, higher closes
    # Pure positive money flow -> MFI should equal 100.0
    prices_up = [10.0 + i * 2.0 for i in range(20)]
    highs_up = [p + 1.0 for p in prices_up]
    lows_up = [p - 1.0 for p in prices_up]
    volumes = [1000.0] * 20

    mfi_up = TechnicalIndicators.mfi(prices_up, highs_up, lows_up, volumes, period=14)
    assert mfi_up is not None
    assert mfi_up == 100.0

    # 20 bars of consecutive lower lows, lower highs, lower closes
    # Pure negative money flow -> MFI should equal 0.0
    prices_down = [100.0 - i * 2.0 for i in range(20)]
    highs_down = [p + 1.0 for p in prices_down]
    lows_down = [p - 1.0 for p in prices_down]

    mfi_down = TechnicalIndicators.mfi(
        prices_down, highs_down, lows_down, volumes, period=14
    )
    assert mfi_down is not None
    assert mfi_down == 0.0

    # Alternating prices: strictly between 0 and 100
    prices_alt = [10.0, 12.0, 11.0, 13.0, 12.0, 14.0] * 4
    highs_alt = [p + 1.0 for p in prices_alt]
    lows_alt = [p - 1.0 for p in prices_alt]
    v_alt = [1000.0] * len(prices_alt)

    mfi_alt = TechnicalIndicators.mfi(prices_alt, highs_alt, lows_alt, v_alt, period=14)
    assert mfi_alt is not None
    assert 0.0 < mfi_alt < 100.0

    # Insufficient bars returns None
    assert (
        TechnicalIndicators.mfi(
            prices_up[:10], highs_up[:10], lows_up[:10], volumes[:10], period=14
        )
        is None
    )

    # Length mismatch raises ValidationError
    with pytest.raises(ValidationError):
        TechnicalIndicators.mfi(prices_up, highs_up[:10], lows_up, volumes, period=14)


@pytest.mark.unit
def test_adx_welles_wilder_directional_integrity():
    # 40 bars of steady uptrend: H increasing more than L
    # Should yield +DI strictly greater than -DI and high ADX
    prices = [100.0 + i * 2.0 for i in range(40)]
    highs = [p + 2.0 for p in prices]
    lows = [p - 0.5 for p in prices]

    res = TechnicalIndicators.adx(prices, highs, lows, period=14)
    assert res is not None
    assert res["plus_di"] > res["minus_di"]
    assert res["plus_di"] > 0.0
    assert res["minus_di"] == 0.0
    assert res["adx"] > 25.0
    assert res["trend_strength"] == "STRONG"

    # Missing highs/lows raises ValidationError per ADR 0025
    with pytest.raises(ValidationError):
        TechnicalIndicators.adx(prices, period=14)

    with pytest.raises(ValidationError):
        TechnicalIndicators.adx(prices, highs, None, period=14)

    with pytest.raises(ValidationError):
        TechnicalIndicators.adx(prices, highs[:20], lows, period=14)
