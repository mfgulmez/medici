from decimal import Decimal

import pytest

from src.core.models import MarketRegime, PricePoint
from src.signals.regime_detector import CompositeRegimeDetector


@pytest.fixture
def detector():
    return CompositeRegimeDetector()


def create_price_history(prices):
    import datetime

    base_date = datetime.date(2023, 1, 1)
    history = []
    for i, p in enumerate(prices):
        history.append(
            PricePoint(
                date=base_date + datetime.timedelta(days=i), price=Decimal(str(p))
            )
        )
    return history


def test_bull_regime(detector):
    # Trending up prices, low volatility, breadth > 0.7
    prices = [100.0 + i for i in range(60)]  # Upward trend, low volatility
    market_data = {
        "price_histories": {
            "TIE": create_price_history(prices),
            "FUND1": create_price_history(
                [10.0 + i for i in range(60)]
            ),  # above 20d sma
            "FUND2": create_price_history([10.0 + i for i in range(60)]),
        },
        "policy_rate": 40.0,
        "inflation": 30.0,  # Real rate > 0
    }

    # 0.3 smoothing means first score is 0.3 * raw + 0.7 * 0
    # To get a solid BULL regime (> 0.3), we might need a couple of iterations or large raw score
    # Let's run it a few times to smooth in
    for _ in range(5):
        regime = detector.detect_regime(market_data)

    assert regime == MarketRegime.BULL
    details = detector.get_regime_details()
    assert details["factor_scores"]["trend"] == 0.0
    assert details["factor_scores"]["breadth"] == 1.0


def test_bear_regime(detector):
    # Trending down prices, high volatility, breadth < 0.3
    # For high volatility, let's inject large swings
    import random

    random.seed(42)
    prices = [
        100.0 - i + random.uniform(-10, 10) for i in range(60)
    ]  # Downward trend, high volatility
    market_data = {
        "price_histories": {
            "TIE": create_price_history(prices),
            "FUND1": create_price_history(
                [10.0 - i for i in range(60)]
            ),  # below 20d sma
            "FUND2": create_price_history([10.0 - i for i in range(60)]),
        },
        "policy_rate": 20.0,
        "inflation": 40.0,  # Real rate < 0
    }

    for _ in range(5):
        regime = detector.detect_regime(market_data)

    assert regime == MarketRegime.BEAR


def test_neutral_regime(detector):
    # Mixed signals
    prices = [100.0 if i % 2 == 0 else 102.0 for i in range(60)]  # Flat trend
    market_data = {
        "price_histories": {
            "TIE": create_price_history(prices),
            "FUND1": create_price_history(
                [10.0 + i for i in range(60)]
            ),  # above 20d sma (breadth positive)
            "FUND2": create_price_history(
                [10.0 - i for i in range(60)]
            ),  # below 20d sma
        },
        "policy_rate": 30.0,
        "inflation": 30.0,
    }

    detector.reset()
    regime = detector.detect_regime(market_data)
    assert regime == MarketRegime.NEUTRAL


def test_regime_smoothing(detector):
    # Setup conditions that would give a high raw score
    prices = [100.0 + i for i in range(60)]
    market_data = {
        "price_histories": {"TIE": create_price_history(prices)},
        "policy_rate": 40.0,
        "inflation": 30.0,
    }

    detector.reset()
    assert detector._regime_score == 0.0

    # First iteration - smoothed
    detector.detect_regime(market_data)
    score1 = detector._regime_score
    assert score1 > 0.0
    assert score1 < 1.0  # Due to smoothing alpha 0.3

    # Second iteration - score increases
    detector.detect_regime(market_data)
    score2 = detector._regime_score
    assert score2 > score1


def test_reset_clears_state(detector):
    prices = [100.0 + i for i in range(60)]
    market_data = {"price_histories": {"TIE": create_price_history(prices)}}
    detector.detect_regime(market_data)
    assert detector._regime_score != 0.0

    detector.reset()
    assert detector._regime_score == 0.0
    assert detector._previous_regime == MarketRegime.NEUTRAL


def test_insufficient_data_returns_neutral(detector):
    # Less than 50 data points for SMA
    prices = [100.0 + i for i in range(10)]
    market_data = {"price_histories": {"TIE": create_price_history(prices)}}

    regime = detector.detect_regime(market_data)
    assert regime == MarketRegime.NEUTRAL
    details = detector.get_regime_details()
    assert details["factor_scores"]["trend"] == 0.0


def test_get_regime_details(detector):
    prices = [100.0 + i for i in range(60)]
    market_data = {
        "price_histories": {"TIE": create_price_history(prices)},
        "policy_rate": 40.0,
        "inflation": 30.0,
    }

    detector.detect_regime(market_data)
    details = detector.get_regime_details()

    assert "regime_score" in details
    assert "factor_scores" in details
    assert "confidence_level" in details
    assert "current_regime" in details
    assert "trend" in details["factor_scores"]
    assert "volatility" in details["factor_scores"]
    assert "breadth" in details["factor_scores"]
    assert "macro" in details["factor_scores"]
