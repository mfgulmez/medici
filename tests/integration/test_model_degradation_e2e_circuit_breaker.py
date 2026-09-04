from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import (
    AssetTaxonomy,
    PortfolioSnapshot,
    Signal,
    SignalType,
    StrategyProfile,
    StrategyProfileStatus,
    TradeAction,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.services.strategies import ModelDegradationCircuitBreaker


@pytest.fixture
def memory_db(tmp_path):
    db_file = str(tmp_path / "test_circuit_breaker.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.integration
def test_circuit_breaker_evaluates_real_returns_and_auto_demotes(memory_db):
    adapter = memory_db
    repo = StrategyProfileRepository(adapter)
    mock_storage = MagicMock()

    breaker = ModelDegradationCircuitBreaker(strategy_repository=repo, storage=mock_storage)

    # 1. Create active profile with baseline daily returns (~1% daily gain)
    baseline_returns = [0.010, 0.012, 0.009, 0.011, 0.010, 0.013, 0.010, 0.012]
    profile = StrategyProfile(
        id="strat_active_degrade_01",
        name="Active High Momentum",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={},
        baseline_daily_returns=baseline_returns,
        cliff_risk=0.01,
        created_at=datetime.now(UTC),
    )
    repo.save(profile)

    # 2. Simulate live portfolio snapshots with severe drawdown (-20%) and massive divergence
    # Initial: 100,000 TL -> drops to 78,000 TL
    now = datetime.now(UTC)
    mock_snapshots = [
        PortfolioSnapshot(
            timestamp=now - timedelta(days=5),
            total_value=Decimal("100000.0"),
            holdings={},
            allocation={},
            daily_pnl=Decimal("0.0"),
        ),
        PortfolioSnapshot(
            timestamp=now - timedelta(days=4),
            total_value=Decimal("95000.0"),
            holdings={},
            allocation={},
            daily_pnl=Decimal("-5000.0"),
        ),
        PortfolioSnapshot(
            timestamp=now - timedelta(days=3),
            total_value=Decimal("88000.0"),
            holdings={},
            allocation={},
            daily_pnl=Decimal("-7000.0"),
        ),
        PortfolioSnapshot(
            timestamp=now - timedelta(days=2),
            total_value=Decimal("82000.0"),
            holdings={},
            allocation={},
            daily_pnl=Decimal("-6000.0"),
        ),
        PortfolioSnapshot(
            timestamp=now - timedelta(days=1),
            total_value=Decimal("78000.0"),
            holdings={},
            allocation={},
            daily_pnl=Decimal("-4000.0"),
        ),
    ]
    mock_storage.get_portfolio_snapshots.return_value = mock_snapshots

    # Compute live returns from snapshots:
    live_returns = [
        float((mock_snapshots[i].total_value - mock_snapshots[i - 1].total_value) / mock_snapshots[i - 1].total_value)
        for i in range(1, len(mock_snapshots))
    ]

    # 3. Evaluate health
    result = breaker.evaluate_profile_health(
        profile=profile,
        live_returns=live_returns,
        backtest_returns=profile.baseline_daily_returns,
    )

    # Should be tripped due to severe drawdown (22% > 15%) and tracking error
    assert result.is_tripped is True
    assert result.drawdown > 0.15
    assert result.tripped_reason is not None

    # 4. Trip and auto-demote
    demoted = breaker.trip_and_demote_profile(profile.id, reason=result.tripped_reason)
    assert demoted is True

    # Profile should now be ARCHIVED in DB
    updated_profile = repo.get_by_id(profile.id)
    assert updated_profile is not None
    assert updated_profile.status == StrategyProfileStatus.ARCHIVED
