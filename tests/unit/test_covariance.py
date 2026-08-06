from decimal import Decimal

import pytest

from src.portfolio.covariance import (
    correlation_penalty,
    inverse_volatility_weights,
    rolling_covariance,
)


def test_inverse_volatility_weights():
    volatilities = {"AAPL": 0.2, "GOOG": 0.1, "MSFT": 0.4}
    weights = inverse_volatility_weights(volatilities)
    assert pytest.approx(weights["AAPL"], 0.001) == 0.2857
    assert pytest.approx(weights["GOOG"], 0.001) == 0.5714
    assert pytest.approx(weights["MSFT"], 0.001) == 0.1428
    assert pytest.approx(sum(weights.values())) == 1.0


def test_inverse_volatility_weights_zero_vol():
    volatilities = {"AAPL": 0.0, "GOOG": 0.1}
    weights = inverse_volatility_weights(volatilities)
    assert weights["AAPL"] == 0.5
    assert weights["GOOG"] == 0.5


def test_correlation_penalty_above_threshold():
    corrs = {("A", "B"): 0.8}
    penalty = correlation_penalty("A", ["B"], corrs, threshold=0.7)
    assert pytest.approx(penalty, 0.001) == 0.6667


def test_correlation_penalty_below_threshold():
    corrs = {("A", "B"): 0.5}
    penalty = correlation_penalty("A", ["B"], corrs, threshold=0.7)
    assert penalty == 1.0


def test_correlation_penalty_no_data():
    penalty = correlation_penalty("A", ["B"], {})
    assert penalty == 1.0


def test_rolling_covariance_basic():
    prices = {
        "A": [Decimal(100), Decimal(101), Decimal(102), Decimal(101)],
        "B": [Decimal(50), Decimal(51), Decimal(52), Decimal(50)],
    }
    result = rolling_covariance(prices, window=3)
    assert result is not None
    assert "correlation" in result
    assert "covariance" in result
    assert "volatilities" in result
    assert result["correlation"][("A", "B")] > 0.0
