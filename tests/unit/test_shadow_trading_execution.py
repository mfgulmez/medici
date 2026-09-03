from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import (
    AssetTaxonomy,
    ModelDriftReport,
    ShadowSnapshot,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import (
    ShadowLedgerRepository,
    StrategyProfileRepository,
)
from src.services.shadow import ShadowTradingService


@pytest.fixture
def test_env(tmp_path):
    db_file = str(tmp_path / "test_shadow.db")
    adapter = SQLiteAdapter(db_file)
    profile_repo = StrategyProfileRepository(adapter)
    shadow_repo = ShadowLedgerRepository(adapter)
    market_service = MagicMock()
    return adapter, profile_repo, shadow_repo, market_service


@pytest.mark.unit
def test_shadow_trading_cycle_and_drift_evaluation(test_env):
    adapter, profile_repo, shadow_repo, market_service = test_env

    # 1. Setup a STAGED strategy profile
    profile = StrategyProfile(
        id="strat_shadow_01",
        name="Canary Staged Profile",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 22, "dip_buy_atr_multiplier": 2.40},
        created_at=datetime.now(UTC),
    )
    profile_repo.save(profile)

    service = ShadowTradingService(
        profile_repo=profile_repo,
        shadow_repo=shadow_repo,
        market_service=market_service,
    )

    # 2. Record 5 shadow snapshots simulating daily returns
    dates = [
        date(2026, 9, 1),
        date(2026, 9, 2),
        date(2026, 9, 3),
        date(2026, 9, 4),
        date(2026, 9, 5),
    ]
    vals = [100000.0, 100500.0, 101200.0, 100800.0, 102000.0]
    rets = [0.0, 0.005, 0.0069, -0.0039, 0.0119]

    for i in range(len(dates)):
        snap = ShadowSnapshot(
            id=f"snap_{i}",
            profile_id="strat_shadow_01",
            snapshot_date=dates[i],
            portfolio_value=Decimal(str(vals[i])),
            cash_balance=Decimal("20000.0"),
            daily_return=rets[i],
            tracking_error=0.002,
            is_drift_detected=False,
        )
        shadow_repo.save_snapshot(snap)

    # 3. Evaluate drift telemetry
    drift_report = service.evaluate_tracking_drift(
        "strat_shadow_01", backtest_volatility=0.015
    )
    assert isinstance(drift_report, ModelDriftReport)
    assert drift_report.profile_id == "strat_shadow_01"
    assert drift_report.days_evaluated == 5
    assert drift_report.is_drift_detected is False

    # 4. Record a high-slippage trade and check drift alert detection
    high_drift_snap = ShadowSnapshot(
        id="snap_extreme_drift",
        profile_id="strat_shadow_01",
        snapshot_date=date(2026, 9, 6),
        portfolio_value=Decimal("95000.0"),
        cash_balance=Decimal("20000.0"),
        daily_return=-0.068,
        tracking_error=0.045,  # Exceeds 2 * 0.015 = 0.030 threshold
        is_drift_detected=True,
    )
    shadow_repo.save_snapshot(high_drift_snap)

    drift_alert_report = service.evaluate_tracking_drift(
        "strat_shadow_01", backtest_volatility=0.015
    )
    assert drift_alert_report.is_drift_detected is True
    assert "DRIFT_ALERT" in drift_alert_report.recommendation
