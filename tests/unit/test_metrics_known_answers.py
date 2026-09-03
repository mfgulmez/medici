import math

import numpy as np

from src.backtest.metrics import PerformanceMetrics


def test_sharpe_ratio_known_answers():
    # Constant positive returns of 1% daily vs 0% risk free rate
    daily_returns = np.array([0.01, 0.01, 0.01, 0.01, 0.01], dtype=float)
    # std is 0 -> should be 0.0 (safely avoids div by zero)
    sharpe = PerformanceMetrics.sharpe_ratio(daily_returns, risk_free_rate=0.0)
    assert sharpe == 0.0

    # Deterministic sequence: mean = 0.01, std > 0
    returns = np.array(
        [0.02, 0.00, 0.02, 0.00], dtype=float
    )  # mean = 0.01, sample std = 0.011547
    sharpe_calc = PerformanceMetrics.sharpe_ratio(
        returns, risk_free_rate=0.0, periods=252
    )
    # expected = (0.01 / 0.01154700538) * sqrt(252) ≈ 0.866025 * 15.8745 = 13.7477
    assert 13.0 < sharpe_calc < 14.5


def test_sortino_ratio_known_answers():
    # Only positive returns -> downside deviation is 0 -> default / fallback handled cleanly
    returns = np.array([0.01, 0.02, 0.03, 0.01], dtype=float)
    sortino = PerformanceMetrics.sortino_ratio(returns, risk_free_rate=0.0)
    assert sortino is not None


def test_max_drawdown_known_answers():
    # Equity curve: 100 -> 120 (peak) -> 90 (trough, -25% from peak) -> 110 -> 80 (trough, -33.33% from peak 120)
    equity_curve = np.array([100.0, 120.0, 90.0, 110.0, 80.0])
    res = PerformanceMetrics.max_drawdown(equity_curve)

    assert math.isclose(res["max_drawdown"], (120.0 - 80.0) / 120.0, abs_tol=1e-5)
    assert res["peak_idx"] == 1
    assert res["trough_idx"] == 4


def test_calmar_ratio_known_answers():
    # Total Return = 40% (0.40), Max DD = 20% (0.20), Years = 1.0 -> Calmar = 2.0
    calmar = PerformanceMetrics.calmar_ratio(
        total_return=0.40, max_drawdown=0.20, years=1.0
    )
    assert calmar is not None
    assert math.isclose(calmar, 2.0, abs_tol=1e-4)


def test_var_and_cvar_95():
    # Generate standard normal returns
    np.random.seed(42)
    returns = np.random.normal(0.001, 0.02, 1000)

    var_95 = PerformanceMetrics.value_at_risk(returns, confidence=0.95)
    cvar_95 = PerformanceMetrics.conditional_var(returns, confidence=0.95)

    assert var_95 is not None
    assert cvar_95 is not None
    # CVaR is the expected loss beyond VaR, so CVaR loss >= VaR loss
    assert cvar_95 >= var_95
