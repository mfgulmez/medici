import logging
import sqlite3
import typing
from datetime import datetime

from src.core.resilience import sqlite_retry

logger = logging.getLogger(__name__)


class PolicyRateRepository:
    """Repository for storing and querying historical TCMB policy and repo rate data."""

    def __init__(
        self, db_path: str = "data/medici.db", conn: sqlite3.Connection | None = None
    ) -> None:
        self.db_path = db_path
        self._external_conn = conn
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        if self._external_conn is not None:
            return self._external_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @sqlite_retry()
    def _init_db(self) -> None:
        """Initialize SQLite table for policy rate history."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS policy_rate_history (
                        date TEXT PRIMARY KEY,
                        policy_rate REAL NOT NULL,
                        series_code TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_policy_rate_date ON policy_rate_history(date)
                    """
                )
        finally:
            if should_close:
                conn.close()

    @sqlite_retry()
    def upsert_batch(self, records: list[dict[str, typing.Any]]) -> int:
        """Batch upsert policy rate records into policy_rate_history table.

        Expected record keys: 'date', 'policy_rate', 'series_code'.
        """
        if not records:
            return 0

        now_str = datetime.now().isoformat()
        inserted_count = 0

        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            with conn:
                for r in records:
                    conn.execute(
                        """
                        INSERT INTO policy_rate_history (date, policy_rate, series_code, updated_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(date) DO UPDATE SET
                            policy_rate = excluded.policy_rate,
                            series_code = excluded.series_code,
                            updated_at = excluded.updated_at
                        """,
                        (
                            str(r["date"])[:10],
                            float(r["policy_rate"]),
                            str(r.get("series_code", "TP.KTF17")),
                            now_str,
                        ),
                    )
                    inserted_count += 1
            return inserted_count
        finally:
            if should_close:
                conn.close()

    def get_rate_for_date(self, as_of_date: str) -> float | None:
        """Zero look-ahead query: returns the latest policy rate effective on or before as_of_date."""
        dt_str = str(as_of_date)[:10]
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT policy_rate
                FROM policy_rate_history
                WHERE date <= ?
                ORDER BY date DESC
                LIMIT 1
                """,
                (dt_str,),
            )
            row = cursor.fetchone()
            return float(row["policy_rate"]) if row else None
        finally:
            if should_close:
                conn.close()

    def get_all_ordered(self) -> list[dict[str, typing.Any]]:
        """Retrieve all policy rate records ordered chronologically."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT date, policy_rate, series_code, updated_at
                FROM policy_rate_history
                ORDER BY date ASC
                """
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            if should_close:
                conn.close()

    def get_rate_series(self, start_date: str, end_date: str) -> dict[str, float]:
        """Retrieve policy rates between start_date and end_date inclusive (format: 'YYYY-MM-DD')."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT date, policy_rate
                FROM policy_rate_history
                WHERE date >= ? AND date <= ?
                ORDER BY date ASC
                """,
                (str(start_date)[:10], str(end_date)[:10]),
            )
            rows = cursor.fetchall()
            return {row["date"]: float(row["policy_rate"]) for row in rows}
        finally:
            if should_close:
                conn.close()

    def get_latest_rate(self) -> float | None:
        """Returns the most recent published policy rate."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT policy_rate
                FROM policy_rate_history
                ORDER BY date DESC
                LIMIT 1
                """
            )
            row = cursor.fetchone()
            return float(row["policy_rate"]) if row else None
        finally:
            if should_close:
                conn.close()

    def count(self) -> int:
        """Returns total number of stored policy rate records."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM policy_rate_history")
            row = cursor.fetchone()
            return row[0] if row else 0
        finally:
            if should_close:
                conn.close()
