from decimal import Decimal

import numpy as np
import pytest

from src.backtest.models import BacktestConfig, BacktestResult, DailySnapshot
from src.backtest.monte_carlo import MonteCarloValidator


@pytest.mark.unit
def test_stationary_block_bootstrap_preserves_mean_and_variance():
    # 250 daily returns with known mean and variance
    rng = np.random.RandomState(42)
    original_returns = rng.normal(loc=0.001, scale=0.015, size=250)

    validator = MonteCarloValidator(n_simulations=100, seed=42)

    sample_means = []
    sample_stds = []

    for _ in range(50):
        boot_sample = validator._stationary_block_bootstrap_sample(original_returns)
        assert len(boot_sample) == len(original_returns)
        sample_means.append(float(np.mean(boot_sample)))
        sample_stds.append(float(np.std(boot_sample)))

    # Expected value of bootstrap mean is empirical mean
    avg_boot_mean = float(np.mean(sample_means))
    avg_boot_std = float(np.mean(sample_stds))

    assert pytest.approx(avg_boot_mean, abs=0.002) == float(np.mean(original_returns))
    assert pytest.approx(avg_boot_std, abs=0.002) == float(np.std(original_returns))


@pytest.mark.unit
def test_stationary_block_bootstrap_preserves_autocorrelation_vs_iid():
    # Construct persistent AR(1) process: X_t = 0.7 * X_{t-1} + epsilon_t
    rng = np.random.RandomState(123)
    n = 500
    eps = rng.normal(0, 0.01, size=n)
    ar1 = np.empty(n)
    ar1[0] = eps[0]
    for t in range(1, n):
        ar1[t] = 0.70 * ar1[t - 1] + eps[t]

    def lag1_autocorr(series: np.ndarray) -> float:
        return float(np.corrcoef(series[:-1], series[1:])[0, 1])

    orig_autocorr = lag1_autocorr(ar1)
    assert orig_autocorr > 0.55  # Strong serial dependence

    validator = MonteCarloValidator(n_simulations=100, seed=123)

    # 1. Stationary block bootstrap (L=15)
    sbb_autocorrs = []
    for _ in range(50):
        sample = validator._stationary_block_bootstrap_sample(ar1, expected_block_length=15)
        sbb_autocorrs.append(lag1_autocorr(sample))

    # 2. Naive IID choice
    iid_autocorrs = []
    for _ in range(50):
        iid_sample = rng.choice(ar1, size=n, replace=True)
        iid_autocorrs.append(lag1_autocorr(iid_sample))

    avg_sbb_autocorr = float(np.mean(sbb_autocorrs))
    avg_iid_autocorr = float(np.mean(iid_autocorrs))

    # SBB retains substantial autocorrelation
    assert avg_sbb_autocorr > 0.40
    # Naive IID destroys autocorrelation (~0)
    assert abs(avg_iid_autocorr) < 0.15
    assert avg_sbb_autocorr > avg_iid_autocorr + 0.30


@pytest.mark.unit
def test_stationary_block_bootstrap_validation_pipeline():
    snapshots = [
        DailySnapshot(
            date=f"2026-01-{i+1:02d}",
            total_value=Decimal(str(round(10000.0 * (1.0 + 0.005 * i), 2))),
            cash=Decimal("1000.0"),
            holdings={},
            active_signals=0,
            daily_return=0.005,
            portfolio_drawdown=0.0,
        )
        for i in range(30)
    ]

    config = BacktestConfig(
        start_date="2026-01-01",
        end_date="2026-01-30",
        initial_capital=Decimal("10000.0"),
        risk_free_rate=0.40,
    )

    res = BacktestResult(
        config=config,
        total_return_pct=15.0,
        cagr=0.20,
        sharpe_ratio=2.5,
        sortino_ratio=3.0,
        max_drawdown_pct=2.0,
        final_value=snapshots[-1].total_value,
        total_trades_executed=0,
        daily_snapshots=snapshots,
        trades=[],
        asset_metrics={},
    )

    validator = MonteCarloValidator(n_simulations=50, confidence_level=0.95, seed=42)
    mc_res = validator.bootstrap_returns(res)

    assert mc_res.method == "bootstrap"
    assert mc_res.n_simulations == 50
    assert mc_res.return_ci_lower <= mc_res.return_median <= mc_res.return_ci_upper
    assert 0.0 <= mc_res.p_value <= 1.0
