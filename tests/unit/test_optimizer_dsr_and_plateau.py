import numpy as np
import pytest

from src.backtest.metrics import PerformanceMetrics
from src.backtest.models import OptimizationResult


@pytest.mark.unit
def test_return_distribution_moments_normal() -> None:
    """Verify return distribution moments for standard synthetic normal returns."""
    np.random.seed(42)
    # Generate 1000 standard normal daily returns
    returns = np.random.normal(0.001, 0.02, 1000)
    T, mean, var, skew, kurt = PerformanceMetrics.return_distribution_moments(returns)

    assert T == 1000
    assert np.isclose(mean, 0.001, atol=0.005)
    assert np.isclose(var, 0.0004, atol=0.0002)
    assert np.isclose(skew, 0.0, atol=0.2)
    # Pearson kurtosis for normal is ~3.0
    assert np.isclose(kurt, 3.0, atol=0.4)


@pytest.mark.unit
def test_return_distribution_moments_empty_and_constant() -> None:
    """Verify defensive handling for empty, short, and constant return arrays."""
    # Empty
    T, mean, var, skew, kurt = PerformanceMetrics.return_distribution_moments([])
    assert T == 0
    assert mean == 0.0
    assert var == 0.0
    assert skew == 0.0
    assert kurt == 3.0

    # Constant returns (zero variance)
    const_returns = [0.01, 0.01, 0.01, 0.01]
    T, mean, var, skew, kurt = PerformanceMetrics.return_distribution_moments(
        const_returns
    )
    assert T == 4
    assert np.isclose(mean, 0.01)
    assert var == 0.0
    assert skew == 0.0
    assert kurt == 3.0


@pytest.mark.unit
def test_probabilistic_sharpe_ratio_properties() -> None:
    """Verify PSR properties: PSR(SR=0) = 0.5, higher SR -> higher PSR."""
    # When observed Sharpe equals benchmark, PSR is exactly 0.50
    psr_neutral = PerformanceMetrics.probabilistic_sharpe_ratio(
        observed_sharpe=0.0,
        benchmark_sharpe=0.0,
        n_observations=252,
        skewness=0.0,
        kurtosis=3.0,
    )
    assert np.isclose(psr_neutral, 0.50, atol=1e-3)

    # Positive Sharpe gives PSR > 0.50
    psr_pos = PerformanceMetrics.probabilistic_sharpe_ratio(
        observed_sharpe=1.5,
        benchmark_sharpe=0.0,
        n_observations=252,
        skewness=0.0,
        kurtosis=3.0,
    )
    assert psr_pos > 0.99

    # Negative Sharpe gives PSR < 0.50
    psr_neg = PerformanceMetrics.probabilistic_sharpe_ratio(
        observed_sharpe=-1.0,
        benchmark_sharpe=0.0,
        n_observations=252,
        skewness=0.0,
        kurtosis=3.0,
    )
    assert psr_neg < 0.01


@pytest.mark.unit
def test_probabilistic_sharpe_ratio_fat_tails() -> None:
    """Verify that fat tails (high kurtosis) decrease confidence (lower PSR for positive Sharpe)."""
    psr_normal = PerformanceMetrics.probabilistic_sharpe_ratio(
        observed_sharpe=0.10,
        benchmark_sharpe=0.0,
        n_observations=252,
        skewness=0.0,
        kurtosis=3.0,
    )
    psr_fat_tails = PerformanceMetrics.probabilistic_sharpe_ratio(
        observed_sharpe=0.10,
        benchmark_sharpe=0.0,
        n_observations=252,
        skewness=0.0,
        kurtosis=10.0,
    )
    assert psr_normal > psr_fat_tails


@pytest.mark.unit
def test_deflated_sharpe_ratio_properties() -> None:
    """Verify DSR monotonicity: more trials K increases hurdle SR0 and deflates Sharpe significance."""
    trial_sharpes_small = [0.2, 0.5, 0.8, 1.1, 1.4]  # K=5, std ~ 0.47
    trial_sharpes_large = list(np.linspace(0.1, 1.5, 100))  # K=100

    dsr_k5, sr0_k5, pval_k5 = PerformanceMetrics.deflated_sharpe_ratio(
        observed_sharpe=1.4,
        all_trial_sharpes=trial_sharpes_small,
        n_observations=252,
        skewness=0.0,
        kurtosis=3.0,
    )

    dsr_k100, sr0_k100, pval_k100 = PerformanceMetrics.deflated_sharpe_ratio(
        observed_sharpe=1.4,
        all_trial_sharpes=trial_sharpes_large,
        n_observations=252,
        skewness=0.0,
        kurtosis=3.0,
    )

    # Hurdle SR0 must be higher for K=100 than K=5
    assert sr0_k100 > sr0_k5
    # DSR must be lower (deflated) for K=100 than K=5
    assert dsr_k100 < dsr_k5
    # p-value = 1.0 - DSR
    assert np.isclose(pval_k5, 1.0 - dsr_k5)
    assert np.isclose(pval_k100, 1.0 - dsr_k100)


@pytest.mark.unit
def test_deflated_sharpe_ratio_single_trial_and_zero_variance() -> None:
    """Verify graceful handling when K=1 or variance across trials is zero."""
    # K = 1
    dsr, sr0, pval = PerformanceMetrics.deflated_sharpe_ratio(
        observed_sharpe=1.2,
        all_trial_sharpes=[1.2],
        n_observations=252,
    )
    assert sr0 == 0.0
    assert dsr > 0.90
    assert np.isclose(pval, 1.0 - dsr)

    # Zero variance across trials
    dsr_zv, sr0_zv, pval_zv = PerformanceMetrics.deflated_sharpe_ratio(
        observed_sharpe=1.2,
        all_trial_sharpes=[1.2, 1.2, 1.2],
        n_observations=252,
    )
    assert sr0_zv == 0.0
    assert np.isclose(dsr_zv, dsr)


@pytest.mark.unit
def test_plateau_breadth_and_cliff_risk_scoring() -> None:
    """Verify plateau breadth scoring and cliff risk calculation."""
    scores = [10.0, 9.0, 8.0, 5.0, 4.0, -1.0, -2.0, -5.0, 0.0, 6.0]  # 10 scores
    best_score = 10.0
    # Scores >= 5.0 (50% of 10.0): 10.0, 9.0, 8.0, 5.0, 6.0 = 5 out of 10 = 0.50
    breadth = PerformanceMetrics.plateau_breadth(
        scores, best_score=best_score, threshold_ratio=0.5
    )
    assert breadth == 0.50

    # Negative best score fallback (counts positive scores: 0 out of 5)
    neg_scores = [-1.0, -2.0, -3.0, -4.0, -5.0]
    breadth_neg = PerformanceMetrics.plateau_breadth(neg_scores, best_score=-1.0)
    assert breadth_neg == 0.0

    # Cliff risk inversion
    assert PerformanceMetrics.cliff_risk(0.85) == 0.15
    assert PerformanceMetrics.cliff_risk(1.0) == 0.0
    assert PerformanceMetrics.cliff_risk(0.0) == 1.0


@pytest.mark.unit
def test_optimization_result_model_backward_compatibility() -> None:
    """Verify OptimizationResult backward-compatible instantiation with None defaults."""
    res = OptimizationResult(
        best_params={"rsi_oversold": 30},
        best_score=5.0,
        objective="pure_alpha",
        method="bayesian",
        total_combinations_tested=50,
        execution_time_seconds=12.5,
    )
    assert res.deflated_sharpe_ratio is None
    assert res.dsr_p_value is None
    assert res.plateau_breadth is None
    assert res.cliff_risk is None

    # Serialization and deserialization roundtrip
    dumped = res.model_dump(mode="json")
    assert "deflated_sharpe_ratio" in dumped
    assert dumped["deflated_sharpe_ratio"] is None

    reconstructed = OptimizationResult.model_validate(dumped)
    assert reconstructed.best_score == 5.0
    assert reconstructed.deflated_sharpe_ratio is None
