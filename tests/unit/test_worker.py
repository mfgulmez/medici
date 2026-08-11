from unittest.mock import MagicMock, patch

import pytest

import src.worker as worker_module


@pytest.mark.asyncio
async def test_get_scheduler_and_startup(monkeypatch):
    with patch("src.worker.load_config") as mock_load_config, \
         patch("src.worker.build_app") as mock_build_app, \
         patch("src.worker.MediciScheduler") as mock_scheduler_cls:

        monkeypatch.setattr(worker_module, "_components", None)
        monkeypatch.setattr(worker_module, "_scheduler_instance", None)

        mock_config = MagicMock()
        mock_load_config.return_value = mock_config
        mock_app = {"storage": MagicMock(), "kap_adapter": MagicMock()}
        mock_build_app.return_value = mock_app
        mock_sched = MagicMock()
        mock_scheduler_cls.return_value = mock_sched

        # Test startup
        ctx = {}
        await worker_module.startup(ctx)

        assert worker_module._scheduler_instance == mock_sched
        assert ctx["scheduler"] == mock_sched
        assert ctx["components"] == mock_app
        mock_load_config.assert_called_once()
        mock_build_app.assert_called_once_with(mock_config)


@pytest.mark.asyncio
async def test_background_task_wrappers(monkeypatch):
    mock_sched = MagicMock()
    monkeypatch.setattr(worker_module, "_scheduler_instance", mock_sched)
    ctx = {"scheduler": mock_sched}

    await worker_module.fetch_and_cache_prices(ctx)
    mock_sched.fetch_and_cache_prices.assert_called_once()

    await worker_module.take_portfolio_snapshot(ctx)
    mock_sched.take_portfolio_snapshot.assert_called_once()

    await worker_module.evaluate_signals(ctx)
    mock_sched.evaluate_signals.assert_called_once()

    await worker_module.check_kap_disclosures(ctx)
    mock_sched.check_kap_disclosures.assert_called_once()

    await worker_module.check_rebalance(ctx)
    mock_sched.check_rebalance.assert_called_once()

    await worker_module.send_daily_report(ctx)
    mock_sched.send_daily_report.assert_called_once()

    await worker_module.send_weekly_report(ctx)
    mock_sched.send_weekly_report.assert_called_once()


@pytest.mark.asyncio
async def test_worker_shutdown(monkeypatch):
    mock_storage = MagicMock()
    mock_kap = MagicMock()
    mock_components = {"storage": mock_storage, "kap_adapter": mock_kap}
    monkeypatch.setattr(worker_module, "_components", mock_components)

    ctx = {"components": mock_components}
    await worker_module.shutdown(ctx)
    mock_storage.close.assert_called_once()
    mock_kap.close.assert_called_once()


def test_worker_settings():
    settings = worker_module.WorkerSettings
    assert len(settings.functions) == 7
    assert len(settings.cron_jobs) == 7
    assert settings.max_jobs == 10

