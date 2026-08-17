import os
from unittest.mock import MagicMock, patch

import pytest

from src.worker import on_job_failure, worker_health_check


@pytest.mark.asyncio
async def test_worker_health_check(tmp_path):
    with patch("src.worker.os.path.dirname") as mock_dirname:
        mock_dirname.return_value = str(tmp_path)

        await worker_health_check({})

        # Verify file written
        data_dir = os.path.join(str(tmp_path), "data")
        heartbeat_file = os.path.join(data_dir, ".worker_heartbeat")
        assert os.path.exists(heartbeat_file)


@pytest.mark.asyncio
async def test_worker_health_check_fail():
    with patch("src.worker.os.path.dirname", side_effect=Exception("mock err")):
        # Should catch exception and not fail
        await worker_health_check({})


@pytest.mark.asyncio
async def test_on_job_failure():
    mock_scheduler = MagicMock()
    mock_notification = MagicMock()
    mock_scheduler._notification = mock_notification

    ctx = {"scheduler": mock_scheduler}

    await on_job_failure(ctx, "job123", Exception("Test Error"))

    mock_notification.send_system_alert.assert_called_once()


@pytest.mark.asyncio
async def test_on_job_failure_catch_exception():
    mock_scheduler = MagicMock()
    mock_notification = MagicMock()
    mock_notification.send_system_alert.side_effect = Exception("err")
    mock_scheduler._notification = mock_notification

    ctx = {"scheduler": mock_scheduler}

    await on_job_failure(ctx, "job123", Exception("Test Error"))
