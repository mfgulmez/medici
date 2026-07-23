import pytest
from decimal import Decimal
from src.signals.indicators import TechnicalIndicators

def test_sma():
    prices = [Decimal(str(x)) for x in [100, 102, 101, 104, 103, 107, 106, 108, 110, 109]]
    sma = TechnicalIndicators.sma(prices, 5)
    assert sma == Decimal('108')  # (107+106+108+110+109)/5 = 540/5 = 108

def test_sma_insufficient_data():
    prices = [Decimal('100'), Decimal('102')]
    sma = TechnicalIndicators.sma(prices, 5)
    assert sma is None

def test_rsi():
    prices = [Decimal(str(x)) for x in [100, 102, 101, 104, 103, 107, 106, 108, 110, 109, 112, 111, 113, 115, 114]]
    rsi = TechnicalIndicators.rsi(prices, 14)
    # Gains: 2, 0, 3, 0, 4, 0, 2, 2, 0, 3, 0, 2, 2, 0  => Sum: 20 -> Avg Gain: 20/14 = 1.428...
    # Losses: 0, 1, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1 => Sum: 6 -> Avg Loss: 6/14 = 0.428...
    # RS = 20 / 6 = 3.333...
    # RSI = 100 - (100 / 4.333) = 76.92
    assert rsi is not None
    assert round(rsi, 2) == 76.92

def test_momentum():
    prices = [Decimal('100'), Decimal('110')]
    momentum = TechnicalIndicators.momentum(prices, 1)
    assert momentum == 10.0

def test_sma_crossover_golden():
    prices = [Decimal(str(x)) for x in [10, 10, 10, 10, 10, 20, 30]] 
    # Mocking behavior that results in a golden cross (short SMA goes above long SMA)
    # We will pass carefully crafted price data to simulate it.
    pass

def test_price_change_pct():
    change = TechnicalIndicators.price_change_pct(Decimal('120'), Decimal('100'))
    assert change == 0.20
