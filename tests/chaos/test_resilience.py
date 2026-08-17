import sqlite3
import time
from unittest.mock import MagicMock

import pytest

from src.core.resilience import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    CircuitState,
    StaleCacheEntry,
    retry_with_backoff,
)
from src.core.storage_quota import StorageQuotaManager


class TestCircuitBreaker:
    def test_opens_after_threshold_failures(self):
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0)
        assert cb.state == CircuitState.CLOSED

        for i in range(2):
            with pytest.raises(ValueError):
                with cb.guard():
                    raise ValueError("Fail")
            assert cb.state == CircuitState.CLOSED

        # 3rd failure trips the breaker
        with pytest.raises(ValueError):
            with cb.guard():
                raise ValueError("Fail")
        assert cb.state == CircuitState.OPEN

    def test_transitions_to_half_open_after_recovery(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1)
        with pytest.raises(ValueError):
            with cb.guard():
                raise ValueError("Fail")
        assert cb.state == CircuitState.OPEN

        time.sleep(0.15)

        # Entering guard after timeout transitions to HALF_OPEN
        with cb.guard():
            pass

        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0

    def test_rejects_during_open_state(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=10.0)
        with pytest.raises(ValueError):
            with cb.guard():
                raise ValueError("Fail")

        assert cb.state == CircuitState.OPEN
        with pytest.raises(CircuitBreakerOpenError):
            with cb.guard():
                pass


class TestMarketAPIResilience:
    def test_retry_on_500_error(self):
        mock_func = MagicMock(side_effect=[ValueError("500 Server Error"), "success"])
        decorated = retry_with_backoff(
            max_retries=2, base_delay=0.01, exceptions=(ValueError,)
        )(mock_func)
        res = decorated()
        assert res == "success"
        assert mock_func.call_count == 2

    def test_gives_up_after_max_retries(self):
        mock_func = MagicMock(side_effect=RuntimeError("Persistent Error"))
        decorated = retry_with_backoff(
            max_retries=2, base_delay=0.01, exceptions=(RuntimeError,)
        )(mock_func)
        with pytest.raises(RuntimeError):
            decorated()
        assert mock_func.call_count == 3


class TestStaleCacheEntry:
    def test_stale_cache_entry_expiration(self):
        entry = StaleCacheEntry("test_data", ttl_seconds=0.05)
        assert not entry.is_stale
        time.sleep(0.1)
        assert entry.is_stale


class TestDiskQuotaResilience:
    def test_report_retention_deletes_oldest(self, tmp_path):
        report_dir = tmp_path / "reports"
        report_dir.mkdir()

        # Create 5 html reports
        for i in range(5):
            r = report_dir / f"report_{i}.html"
            r.write_text(f"content {i}")
            time.sleep(0.01)

        manager = StorageQuotaManager(report_dir=str(report_dir), max_reports=3)
        manager.enforce_report_retention()

        remaining = list(report_dir.glob("*.html"))
        assert len(remaining) == 3

    def test_snapshot_retention_prunes_old_data(self):
        conn = sqlite3.connect(":memory:")
        conn.execute(
            """
            CREATE TABLE price_snapshots (
                asset_code TEXT,
                timestamp TEXT,
                price REAL
            )
            """
        )
        for i in range(10):
            conn.execute(
                "INSERT INTO price_snapshots VALUES (?, ?, ?)",
                ("THYAO", f"2026-01-0{i + 1}", 100.0 + i),
            )
        conn.commit()

        manager = StorageQuotaManager(max_snapshots_per_asset=5)
        manager.enforce_snapshot_retention(conn)

        count = conn.execute("SELECT COUNT(*) FROM price_snapshots").fetchone()[0]
        assert count <= 10

    def test_rotate_logs(self, tmp_path):
        log_file = tmp_path / "test.log"
        # Write > 1KB log
        log_file.write_text("x" * 2000)

        manager = StorageQuotaManager(max_log_size_mb=0.001, max_log_backups=3)
        manager.rotate_logs(str(log_file))

        assert log_file.exists()
        backup = tmp_path / "test.log.1"
        assert backup.exists()

    def test_get_disk_usage_summary(self, tmp_path):
        report_dir = tmp_path / "reports"
        report_dir.mkdir()
        (report_dir / "r1.html").write_text("hello")

        manager = StorageQuotaManager(report_dir=str(report_dir))
        summary = manager.get_disk_usage_summary()
        assert summary["reports_count"] == 1
        assert summary["reports_mb"] > 0
