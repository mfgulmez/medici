import sys
import subprocess
from pathlib import Path


def test_locustfile_scenarios_in_subprocess():
    """
    Test that locustfile.py is valid and task methods execute cleanly without errors.
    Runs in a clean subprocess to prevent gevent monkey-patching from interfering with pytest-xdist workers.
    """
    locust_file = Path("tests/performance/locustfile.py").resolve()
    assert locust_file.exists()

    script = """
from unittest.mock import MagicMock
import locustfile
from locustfile import DashboardUser

env = MagicMock()
env.host = "http://localhost:8000"
user = DashboardUser(env)

mock_response = MagicMock()
mock_response.status_code = 200
mock_response.__enter__.return_value = mock_response
user.client = MagicMock()
user.client.get.return_value = mock_response

user.get_portfolio()
user.get_market()
user.get_signals()
user.get_performance()
user.get_sync_status()

assert user.client.get.call_count == 5
assert mock_response.success.call_count == 5
assert mock_response.failure.call_count == 0

# Test failure branch
mock_fail = MagicMock()
mock_fail.status_code = 500
mock_fail.__enter__.return_value = mock_fail
user.client.get.return_value = mock_fail

user.get_portfolio()
assert mock_fail.failure.call_count == 1
print("ALL_SCENARIOS_PASSED")
"""
    import os
    import sys

    root_dir = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    perf_dir = os.path.join(root_dir, "tests", "performance")
    script_with_path = (
        f"import sys\nsys.path.insert(0, r'{root_dir}')\nsys.path.insert(0, r'{perf_dir}')\n"
        + script
    )
    res = subprocess.run(
        [sys.executable, "-c", script_with_path], capture_output=True, text=True
    )
    assert res.returncode == 0, (
        f"Locust scenario test failed in subprocess:\nSTDERR: {res.stderr}\nSTDOUT: {res.stdout}"
    )
    assert "ALL_SCENARIOS_PASSED" in res.stdout
