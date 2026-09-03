import logging
import sqlite3
import typing
from datetime import datetime

from src.core.resilience import sqlite_retry

logger = logging.getLogger(__name__)


class CPIHistoryRepository:
    """Repository for storing and querying historical macroeconomic CPI (TÜFE) data."""

    def __init__(
        self, db_path: str = "data/medici.db", conn: sqlite3.Connection | None = None
    ) -> None:
        self.db_path = db_path
        self._external_conn = conn

    def _get_connection(self) -> sqlite3.Connection:
        if self._external_conn is not None:
            return self._external_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    @sqlite_retry()
    def upsert_batch(self, records: list[dict[str, typing.Any]]) -> int:
        """Batch upsert CPI records into cpi_history table.

        Expected record keys: 'year_month', 'cpi_index', 'yoy_rate', 'mom_rate', 'release_date'.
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
                        INSERT INTO cpi_history (year_month, cpi_index, yoy_rate, mom_rate, release_date, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(year_month) DO UPDATE SET
                            cpi_index = excluded.cpi_index,
                            yoy_rate = excluded.yoy_rate,
                            mom_rate = excluded.mom_rate,
                            release_date = excluded.release_date,
                            updated_at = excluded.updated_at
                        """,
                        (
                            r["year_month"],
                            float(r["cpi_index"]),
                            float(r["yoy_rate"])
                            if r.get("yoy_rate") is not None
                            else None,
                            float(r["mom_rate"])
                            if r.get("mom_rate") is not None
                            else None,
                            str(r["release_date"]),
                            now_str,
                        ),
                    )
                    inserted_count += 1
            return inserted_count
        finally:
            if should_close:
                conn.close()

    def get_cpi_range(self, start_ym: str, end_ym: str) -> list[dict[str, typing.Any]]:
        """Retrieve CPI points between start_ym and end_ym inclusive (format: 'YYYY-MM')."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT year_month, cpi_index, yoy_rate, mom_rate, release_date, updated_at
                FROM cpi_history
                WHERE year_month >= ? AND year_month <= ?
                ORDER BY year_month ASC
                """,
                (start_ym, end_ym),
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            if should_close:
                conn.close()

    def get_all_ordered(self) -> list[dict[str, typing.Any]]:
        """Retrieve all CPI points ordered chronologically by year_month."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT year_month, cpi_index, yoy_rate, mom_rate, release_date, updated_at
                FROM cpi_history
                ORDER BY year_month ASC
                """
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            if should_close:
                conn.close()

    def get_latest_published(self, as_of_date: str) -> dict[str, typing.Any] | None:
        """Look-ahead bias safe retrieval: returns the latest CPI point released on or before as_of_date."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT year_month, cpi_index, yoy_rate, mom_rate, release_date, updated_at
                FROM cpi_history
                WHERE release_date <= ?
                ORDER BY release_date DESC, year_month DESC
                LIMIT 1
                """,
                (as_of_date,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            if should_close:
                conn.close()

    def count(self) -> int:
        """Returns total number of stored CPI records."""
        conn = self._get_connection()
        should_close = self._external_conn is None
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM cpi_history")
            row = cursor.fetchone()
            return row[0] if row else 0
        finally:
            if should_close:
                conn.close()
