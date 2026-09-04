from unittest.mock import MagicMock

import pytest

from scheduler import MediciScheduler
from src.worker import WorkerSettings


@pytest.mark.unit
def test_worker_settings_registers_governance_cron_jobs():
    cron_jobs = WorkerSettings.cron_jobs
    job_function_names = [j.coroutine.__name__ for j in cron_jobs]

    assert "run_shadow_cycle" in job_function_names
    assert "evaluate_model_degradation" in job_function_names

    # Check cron timing:
    shadow_job = next(j for j in cron_jobs if j.coroutine.__name__ == "run_shadow_cycle")
    assert shadow_job.hour in ({18}, 18)
    assert shadow_job.minute in ({40}, 40)

    degrade_job = next(
        j for j in cron_jobs if j.coroutine.__name__ == "evaluate_model_degradation"
    )
    assert degrade_job.hour in ({18}, 18)
    assert degrade_job.minute in ({45}, 45)


@pytest.mark.unit
def test_medici_scheduler_executes_governance_tasks():
    mock_shadow_service = MagicMock()
    mock_shadow_service.run_shadow_cycle.return_value = []

    mock_strategy_repo = MagicMock()
    mock_strategy_repo.list_profiles.return_value = []

    mock_storage = MagicMock()
    mock_storage.get_portfolio_snapshots.return_value = []

    mock_notification = MagicMock()

    components = {
        "config": MagicMock(),
        "storage": mock_storage,
        "market_service": MagicMock(),
        "tracker": MagicMock(),
        "valuator": MagicMock(),
        "signal_engine": MagicMock(),
        "regime_detector": MagicMock(),
        "rebalancer": MagicMock(),
        "risk_manager": MagicMock(),
        "notification_service": mock_notification,
        "shadow_service": mock_shadow_service,
        "strategy_repository": mock_strategy_repo,
    }

    scheduler = MediciScheduler(components)

    # Execute shadow cycle
    scheduler.run_shadow_cycle()
    mock_shadow_service.run_shadow_cycle.assert_called_once()

    # Execute degradation check
    scheduler.evaluate_model_degradation()
    mock_strategy_repo.list_profiles.assert_called_once()
