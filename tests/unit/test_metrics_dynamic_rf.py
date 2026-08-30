import numpy as np
import pytest

from src.backtest.metrics import PerformanceMetrics


def test_sharpe_ratio_scalar_vs_aligned_array():
    returns = np.array([0.01, -0.005, 0.02, 0.015, -0.01, 0.008, 0.012])
    scalar_rf = 0.45
    array_rf = np.full(len(returns), 0.45)

    sharpe_scalar = PerformanceMetrics.sharpe_ratio(returns, scalar_rf)
    sharpe_array = PerformanceMetrics.sharpe_ratio(returns, array_rf)

    assert pytest.approx(sharpe_scalar, rel=1e-6) == sharpe_array


def test_sortino_ratio_scalar_vs_aligned_array():
    returns = np.array([0.01, -0.005, 0.02, 0.015, -0.01, 0.008, 0.012])
    scalar_rf = 0.45
    array_rf = np.full(len(returns), 0.45)

    sortino_scalar = PerformanceMetrics.sortino_ratio(returns, scalar_rf)
    sortino_array = PerformanceMetrics.sortino_ratio(returns, array_rf)

    assert pytest.approx(sortino_scalar, rel=1e-6) == sortino_array


def test_sharpe_ratio_time_varying_rf():
    # 5 days at 9% rate, then 5 days at 50% rate
    returns = np.array([0.01] * 5 + [0.01] * 5)
    varying_rf = np.array([0.09] * 5 + [0.50] * 5)

    sharpe_varying = PerformanceMetrics.sharpe_ratio(returns, varying_rf)
    sharpe_flat_high = PerformanceMetrics.sharpe_ratio(returns, 0.50)

    # Varying rate should have higher Sharpe than flat 50% hurdle because first 5 days had lower hurdle (9%)
    assert sharpe_varying > sharpe_flat_high


def test_alpha_beta_with_array_rf():
    returns = np.array([0.01, 0.02, -0.01, 0.015, 0.005])
    bench_returns = np.array([0.008, 0.015, -0.012, 0.01, 0.004])
    array_rf = np.array([0.10, 0.10, 0.20, 0.40, 0.50])

    res = PerformanceMetrics.alpha_beta(returns, bench_returns, array_rf)
    assert "alpha" in res
    assert "beta" in res
    assert "r_squared" in res
    assert not np.isnan(res["alpha"])
    assert not np.isnan(res["beta"])


def test_rolling_sharpe_with_array_rf():
    returns = np.random.normal(0.002, 0.01, size=100)
    varying_rf = np.linspace(0.10, 0.50, 100)

    rolling = PerformanceMetrics.rolling_sharpe(returns, varying_rf, window=20)
    assert len(rolling) == 100
    assert not np.all(rolling == 0.0)
