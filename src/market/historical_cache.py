import logging
import os
import sqlite3
import threading
from datetime import date, datetime
from decimal import Decimal

from src.core.models import PricePoint
from src.core.resilience import sqlite_retry

logger = logging.getLogger(__name__)


class HistoricalPriceRepository:
    """Thread-safe persistent SQLite storage for historical asset prices (L2 cache).

    Stores immutable daily close prices per (asset_code, date) to eliminate redundant
    network queries across backtests and dashboard graph views.
    """

    def __init__(self, db_path: str = "data/cache/historical_prices.db") -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_db()

    @sqlite_retry()
    def _init_db(self) -> None:
        """Create historical_prices table if not exists with WAL mode."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS historical_prices (
                    asset_code TEXT NOT NULL,
                    date TEXT NOT NULL,
                    price TEXT NOT NULL,
                    PRIMARY KEY (asset_code, date)
                )
                """
            )
            # Purge corrupt sub-lira GLD prices caused by US holiday desynchronization
            conn.execute(
                "DELETE FROM historical_prices WHERE asset_code = 'GLD' AND CAST(price AS REAL) < 500.0"
            )
            conn.commit()

    @sqlite_retry()
    def get_prices(
        self, asset_code: str, start_date: date, end_date: date
    ) -> list[PricePoint]:
        """Fetch cached price points for an asset between start_date and end_date."""
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        code_upper = asset_code.upper().strip()

        points: list[PricePoint] = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT date, price FROM historical_prices 
                WHERE asset_code = ? AND date >= ? AND date <= ? 
                ORDER BY date ASC
                """,
                (code_upper, start_str, end_str),
            )
            rows = cursor.fetchall()
            for r_date, r_price in rows:
                try:
                    dt = datetime.strptime(r_date, "%Y-%m-%d").date()
                    points.append(PricePoint(date=dt, price=Decimal(str(r_price))))
                except (ValueError, ArithmeticError):
                    continue
        return points

    @sqlite_retry()
    def save_prices(self, asset_code: str, points: list[PricePoint]) -> None:
        """Batch persist price points for an asset using INSERT OR REPLACE after bad-tick filtering."""
        if not points:
            return

        code_upper = asset_code.upper().strip()
        from src.core.taxonomy import TaxonomyRegistry
        from src.market.bad_tick_filter import BadTickFilter

        filter_engine = BadTickFilter()
        asset_type = TaxonomyRegistry.classify(code_upper)
        cleaned_points, _ = filter_engine.clean_series(code_upper, asset_type, points)

        records = [
            (
                code_upper,
                p.date.strftime("%Y-%m-%d")
                if isinstance(p.date, date)
                else str(p.date)[:10],
                str(p.price),
            )
            for p in cleaned_points
            if p.price is not None and Decimal(str(p.price)) > 0
        ]

        if not records:
            return

        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.executemany(
                    """
                    INSERT OR REPLACE INTO historical_prices (asset_code, date, price)
                    VALUES (?, ?, ?)
                    """,
                    records,
                )
                conn.commit()
