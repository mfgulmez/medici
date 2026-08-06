import pytest
from decimal import Decimal
from src.signals.indicators import TechnicalIndicators


def test_sma():
    prices = [
        Decimal(str(x)) for x in [100, 102, 101, 104, 103, 107, 106, 108, 110, 109]
    ]
    sma = TechnicalIndicators.sma(prices, 5)
    assert sma == Decimal("108")  # (107+106+108+110+109)/5 = 540/5 = 108


def test_sma_insufficient_data():
    prices = [Decimal("100"), Decimal("102")]
    sma = TechnicalIndicators.sma(prices, 5)
    assert sma is None


def test_rsi():
    prices = [
        Decimal(str(x))
        for x in [
            100,
            102,
            101,
            104,
            103,
            107,
            106,
            108,
            110,
            109,
            112,
            111,
            113,
            115,
            114,
        ]
    ]
    rsi = TechnicalIndicators.rsi(prices, 14)
    # Gains: 2, 0, 3, 0, 4, 0, 2, 2, 0, 3, 0, 2, 2, 0  => Sum: 20 -> Avg Gain: 20/14 = 1.428...
    # Losses: 0, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1 => Sum: 6 -> Avg Loss: 6/14 = 0.428...
    # RS = 20 / 6 = 3.333...
    # RSI = 100 - (100 / 4.333) = 76.92
    assert rsi is not None
    assert round(rsi, 2) == 76.92


def test_momentum():
    prices = [Decimal("100"), Decimal("110")]
    momentum = TechnicalIndicators.momentum(prices, 1)
    assert momentum == 10.0


def test_sma_crossover_golden():
    # Long period = 5, short period = 2
    prices = [Decimal(str(x)) for x in [10, 10, 10, 10, 10, 20]]
    # prev_short = sma([10, 10, 10, 10, 10], 2) = 10
    # prev_long = sma([10, 10, 10, 10, 10], 5) = 10
    # curr_short = sma([10, 10, 10, 10, 10, 20], 2) = 15
    # curr_long = sma([10, 10, 10, 10, 10, 20], 5) = 12
    # prev_short <= prev_long (10 <= 10) AND curr_short > curr_long (15 > 12) -> GOLDEN_CROSS
    cross = TechnicalIndicators.sma_crossover(prices, short_period=2, long_period=5)
    assert cross == "GOLDEN_CROSS"


def test_sma_crossover_death():
    prices = [Decimal(str(x)) for x in [20, 20, 20, 20, 20, 10]]
    # prev_short = 20, prev_long = 20
    # curr_short = 15, curr_long = 18
    # prev_short >= prev_long AND curr_short < curr_long -> DEATH_CROSS
    cross = TechnicalIndicators.sma_crossover(prices, short_period=2, long_period=5)
    assert cross == "DEATH_CROSS"


def test_sma_crossover_none():
    prices = [Decimal(str(x)) for x in [10, 10, 10, 10, 10, 10]]
    cross = TechnicalIndicators.sma_crossover(prices, short_period=2, long_period=5)
    assert cross == "NONE"


def test_annualized_volatility():
    # Need at least period + 2 prices for period daily returns. Period=3 -> 5 prices.
    prices = [
        Decimal("100"),
        Decimal("101"),
        Decimal("102"),
        Decimal("101"),
        Decimal("100"),
    ]
    vol = TechnicalIndicators.annualized_volatility(prices, period=3)
    assert vol is not None
    assert vol > 0


def test_atr():
    prices = [
        Decimal("100"),
        Decimal("102"),
        Decimal("101"),
        Decimal("104"),
        Decimal("103"),
    ]
    highs = [
        Decimal("101"),
        Decimal("103"),
        Decimal("102"),
        Decimal("105"),
        Decimal("104"),
    ]
    lows = [
        Decimal("99"),
        Decimal("101"),
        Decimal("100"),
        Decimal("103"),
        Decimal("102"),
    ]
    # period = 3 -> need 4 prices minimum
    atr_val = TechnicalIndicators.atr(prices, highs, lows, period=3)
    assert atr_val is not None
    assert atr_val > 0


def test_atr_fallback():
    prices = [
        Decimal("100"),
        Decimal("102"),
        Decimal("101"),
        Decimal("104"),
        Decimal("103"),
    ]
    atr_val = TechnicalIndicators.atr(prices, period=3)
    assert atr_val is not None
    assert atr_val > 0


def test_rsi_zero_loss():
    prices = [Decimal(str(x)) for x in range(100, 120)]  # constantly going up
    rsi = TechnicalIndicators.rsi(prices, 14)
    assert rsi == 100.0


def test_rsi_zero_gain():
    prices = [Decimal(str(x)) for x in range(120, 100, -1)]  # constantly going down
    rsi = TechnicalIndicators.rsi(prices, 14)
    assert rsi == 0.0


def test_price_change_pct():
    change = TechnicalIndicators.price_change_pct(Decimal("120"), Decimal("100"))
    assert change == 0.20
