from decimal import Decimal

from src.signals.indicators import TechnicalIndicators


def test_ema():
    prices = [Decimal(str(i)) for i in range(1, 25)]
    ema = TechnicalIndicators.ema(prices, period=20)
    assert ema is not None
    assert isinstance(ema, Decimal)

    # insufficient data
    assert TechnicalIndicators.ema(prices, period=30) is None


def test_macd():
    prices = [Decimal(str(100 + i + (i % 3) * 5)) for i in range(1, 40)]
    macd = TechnicalIndicators.macd(prices, fast=12, slow=26, signal=9)
    assert macd is not None
    assert "macd" in macd
    assert "signal" in macd
    assert "histogram" in macd
    assert "crossover" in macd

    # insufficient data
    assert TechnicalIndicators.macd(prices[:20], fast=12, slow=26, signal=9) is None


def test_bollinger_bands():
    prices = [Decimal(str(100 + (i % 5))) for i in range(25)]
    bb = TechnicalIndicators.bollinger_bands(prices, period=20, num_std=2.0)
    assert bb is not None
    assert "upper" in bb
    assert "lower" in bb
    assert "middle" in bb
    assert "bandwidth" in bb
    assert "percent_b" in bb

    assert TechnicalIndicators.bollinger_bands(prices[:10], period=20) is None


def test_stochastic():
    prices = [Decimal(str(100 + (i % 10))) for i in range(20)]
    stoch = TechnicalIndicators.stochastic(prices, k_period=14, d_period=3)
    assert stoch is not None
    assert "k" in stoch
    assert "d" in stoch
    assert "signal" in stoch

    assert TechnicalIndicators.stochastic(prices[:10], k_period=14, d_period=3) is None


def test_adx():
    import pytest

    from src.core.exceptions import ValidationError

    prices = [Decimal(str(100 + i * 2)) for i in range(35)]
    highs = [p + Decimal("1.0") for p in prices]
    lows = [p - Decimal("1.0") for p in prices]

    adx_res = TechnicalIndicators.adx(prices, highs, lows, period=14)
    assert adx_res is not None
    assert "adx" in adx_res
    assert "plus_di" in adx_res
    assert "minus_di" in adx_res
    assert "trend_strength" in adx_res

    assert TechnicalIndicators.adx(prices[:20], highs[:20], lows[:20], period=14) is None

    # Missing highs/lows must raise ValidationError
    with pytest.raises(ValidationError):
        TechnicalIndicators.adx(prices, period=14)

    with pytest.raises(ValidationError):
        TechnicalIndicators.adx(prices, highs[:10], lows, period=14)
