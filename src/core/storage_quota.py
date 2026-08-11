import logging
import sqlite3
from pathlib import Path
from typing import Any

from src.persistence.adapters.sqlite_adapter import sqlite_retry

_logger = logging.getLogger(__name__)

class StorageQuotaManager:
    """Manages storage quotas for reports, snapshots, and logs."""
    
    def __init__(
        self,
        report_dir: str = "reports",
        max_reports: int = 100,
        max_snapshots_per_asset: int = 1000,
        max_log_size_mb: float = 10.0,
        max_log_backups: int = 5
    ):
        self.report_dir = Path(report_dir)
        self.max_reports = max_reports
        self.max_snapshots_per_asset = max_snapshots_per_asset
        self.max_log_size_mb = max_log_size_mb
        self.max_log_backups = max_log_backups
        
    def enforce_report_retention(self) -> None:
        """Deletes oldest HTML reports exceeding the retention limit."""
        if not self.report_dir.exists():
            return
            
        reports = list(self.report_dir.glob("*.html"))
        if len(reports) <= self.max_reports:
            return
            
        # Sort by modification time, oldest first
        reports.sort(key=lambda p: p.stat().st_mtime)
        
        # Delete excess reports
        to_delete = len(reports) - self.max_reports
        for report in reports[:to_delete]:
            try:
                report.unlink()
                _logger.info(f"Deleted old report: {report}")
            except Exception as e:
                _logger.error(f"Failed to delete report {report}: {e}")
                
    @sqlite_retry()
    def enforce_snapshot_retention(self, conn: sqlite3.Connection) -> None:
        """Prunes old price snapshots keeping only the most recent per asset."""
        try:
            with conn:
                conn.execute(
                    """
                    DELETE FROM price_snapshots 
                    WHERE rowid NOT IN (
                        SELECT max_rowid FROM (
                            SELECT asset_code, max(rowid) as max_rowid
                            FROM price_snapshots
                            GROUP BY asset_code
                        )
                    )
                    AND timestamp NOT IN (
                        SELECT timestamp FROM price_snapshots AS ps2 
                        WHERE ps2.asset_code = price_snapshots.asset_code 
                        ORDER BY timestamp DESC LIMIT ?
                    )
                    """,
                    (self.max_snapshots_per_asset,)
                )
                _logger.info(f"Enforced snapshot retention limit: {self.max_snapshots_per_asset}")
        except Exception as e:
            _logger.error(f"Failed to enforce snapshot retention: {e}")

    @sqlite_retry()
    def vacuum_database(self, conn: sqlite3.Connection) -> None:
        """Runs incremental vacuum to reclaim freelist pages."""
        try:
            conn.execute("PRAGMA incremental_vacuum;")
            _logger.info("Executed incremental vacuum on database.")
        except Exception as e:
            _logger.error(f"Failed to execute incremental vacuum: {e}")

            
    def rotate_logs(self, log_path: str) -> None:
        """Rotates logs exceeding the size limit."""
        path = Path(log_path)
        if not path.exists():
            return
            
        size_mb = path.stat().st_size / (1024 * 1024)
        if size_mb <= self.max_log_size_mb:
            return
            
        try:
            # Rotate existing backups
            for i in range(self.max_log_backups - 1, 0, -1):
                backup = path.with_suffix(f"{path.suffix}.{i}")
                next_backup = path.with_suffix(f"{path.suffix}.{i + 1}")
                if backup.exists():
                    backup.replace(next_backup)
                    
            # Rotate current log
            first_backup = path.with_suffix(f"{path.suffix}.1")
            path.replace(first_backup)
            
            # Create new empty log
            path.touch()
            _logger.info(f"Rotated log file {path}")
        except Exception as e:
            _logger.error(f"Failed to rotate log {path}: {e}")
            
    def get_disk_usage_summary(self) -> dict[str, Any]:
        """Returns disk usage summary for managed directories."""
        summary = {
            "reports_mb": 0.0,
            "reports_count": 0,
            "logs_mb": 0.0
        }
        
        if self.report_dir.exists():
            reports = list(self.report_dir.glob("*.html"))
            summary["reports_count"] = len(reports)
            summary["reports_mb"] = sum(p.stat().st_size for p in reports) / (1024 * 1024)
            
        return summary
