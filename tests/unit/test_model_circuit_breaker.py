from datetime import UTC, datetime
from unittest.mock import MagicMock

from src.core.models import AssetTaxonomy, StrategyProfile, StrategyProfileStatus
from src.services.strategies import ModelDegradationCircuitBreaker


def test_circuit_breaker_trips_on_excessive_tracking_error():
    """Verify that a strategy profile with rolling tracking error > 2x benchmark trips the circuit breaker."""
    strat_repo = MagicMock()
    storage = MagicMock()

    active_profile = StrategyProfile(
        id="strat-bist-1",
        name="BIST Alpha Momentum",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 28},
        created_at=datetime.now(UTC),
    )
    strat_repo.get_active_profile_by_taxonomy.return_value = active_profile

    breaker = ModelDegradationCircuitBreaker(
        strategy_repository=strat_repo, storage=storage
    )

    # Live returns with severe divergence vs backtest
    live_returns = [0.01, -0.05, -0.04, 0.02, -0.06, -0.03, -0.05, 0.01, -0.04, -0.02]
    backtest_returns = [0.01, 0.01, 0.01, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01]

    # Benchmark tracking error threshold is 0.02, but actual TE will be > 0.04
    eval_res = breaker.evaluate_profile_health(
        profile=active_profile,
        live_returns=live_returns,
        backtest_returns=backtest_returns,
        tracking_error_threshold=0.02,
        max_drawdown_tolerance=0.10,
    )

    assert eval_res.is_tripped is True
    assert "Tracking error breach" in str(eval_res.tripped_reason)

    # Verify atomic demotion and signal purge
    strat_repo.archive_profile.assert_called_once_with("strat-bist-1")
    storage.deactivate_active_signals_by_taxonomy.assert_called_once_with(
        AssetTaxonomy.BIST_EQUITY
    )


def test_circuit_breaker_passes_on_healthy_model():
    """Verify that a healthy strategy profile stays ACTIVE without tripping."""
    strat_repo = MagicMock()
    storage = MagicMock()

    active_profile = StrategyProfile(
        id="strat-tefas-1",
        name="TEFAS Trend",
        taxonomy=AssetTaxonomy.TEFAS_VARIABLE,
        status=StrategyProfileStatus.ACTIVE,
        params={"sma_short": 20},
        created_at=datetime.now(UTC),
    )

    breaker = ModelDegradationCircuitBreaker(
        strategy_repository=strat_repo, storage=storage
    )

    live_returns = [0.01, 0.012, 0.009, 0.011, 0.010]
    backtest_returns = [0.01, 0.010, 0.010, 0.010, 0.010]

    eval_res = breaker.evaluate_profile_health(
        profile=active_profile,
        live_returns=live_returns,
        backtest_returns=backtest_returns,
        tracking_error_threshold=0.03,
        max_drawdown_tolerance=0.10,
    )

    assert eval_res.is_tripped is False
    assert eval_res.tripped_reason is None
    strat_repo.archive_profile.assert_not_called()
    storage.deactivate_active_signals_by_taxonomy.assert_not_called()
