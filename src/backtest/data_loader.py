import logging
import os
import sqlite3
import typing
from datetime import date, datetime, timedelta
from decimal import Decimal

from src.core.models import PricePoint
from src.core.resilience import sqlite_retry
from src.market.adapters.bist_adapter import BISTAdapter
from src.market.adapters.gold_adapter import GoldAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.tefas_adapter import TEFASAdapter

logger = logging.getLogger(__name__)


class HistoricalDataLoader:
    """
    Preloads historical data for a specific date range into memory.
    Uses a local SQLite disk cache (data/cache/historical_prices.db) to avoid
    re-fetching data from external APIs on every backtest run.

    Look-ahead bias protection:
        Set `simulation_end_date` before running a backtest. When set,
        `get_price()` will refuse to return data beyond that date,
        and `_forward_fill()` will not fill beyond it.
    """

    def __init__(
        self,
        tefas: TEFASAdapter,
        gold: GoldAdapter,
        tcmb: TCMBAdapter,
        cache_dir: str = "data/cache",
        bist: BISTAdapter | None = None,
        ipo: typing.Any = None,
        max_forward_fill_days: int = 5,
    ) -> None:
        self.tefas = tefas
        self.gold = gold
        self.tcmb = tcmb
        self.cache_dir = cache_dir
        self.bist = bist
        self.ipo = ipo
        self.max_forward_fill_days = max_forward_fill_days

        os.makedirs(self.cache_dir, exist_ok=True)
        self.db_path = os.path.join(self.cache_dir, "historical_prices.db")
        self._init_db()

        # In-memory storage structure: date_str -> asset_code -> price
        self.price_history: dict[str, dict[str, Decimal]] = {}
        # In-memory storage for indicators or macro conditions: date_str -> macro_key -> value
        self.macro_history: dict[str, dict[str, Decimal]] = {}

        # Look-ahead bias guard: when set, get_price() returns None for dates after this
        self._simulation_end_date: date | None = None

    @property
    def simulation_end_date(self) -> date | None:
        return self._simulation_end_date

    @simulation_end_date.setter
    def simulation_end_date(self, value: date | None) -> None:
        self._simulation_end_date = value
        if value:
            logger.debug(f"Look-ahead bias guard set: simulation_end_date={value}")

    @sqlite_retry()
    def _init_db(self) -> None:
        """Initialize SQLite cache table."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS historical_prices (
                    asset_code TEXT NOT NULL,
                    date TEXT NOT NULL,
                    price TEXT NOT NULL,
                    PRIMARY KEY (asset_code, date)
                )
            """)
            conn.commit()

    def _get_cached_prices(
        self, asset_code: str, start_str: str, end_str: str
    ) -> list[PricePoint]:
        """Fetch cached price points from SQLite."""
        points = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT date, price FROM historical_prices WHERE asset_code = ? AND date >= ? AND date <= ? ORDER BY date ASC",
                (asset_code, start_str, end_str),
            )
            rows = cursor.fetchall()
            for r_date, r_price in rows:
                dt = datetime.strptime(r_date, "%Y-%m-%d").date()
                points.append(
                    PricePoint(
                        date=dt,
                        price=Decimal(r_price),
                        high=Decimal(r_price),
                        low=Decimal(r_price),
                    )
                )
        return points

    @sqlite_retry()
    def _save_prices_to_cache(
        self, asset_code: str, price_points: list[PricePoint]
    ) -> None:
        """Save new price points into SQLite cache."""
        if not price_points:
            return
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO historical_prices (asset_code, date, price) VALUES (?, ?, ?)",
                [
                    (
                        asset_code,
                        p.date.strftime("%Y-%m-%d")
                        if isinstance(p.date, date)
                        else str(p.date)[:10],
                        str(p.price),
                    )
                    for p in price_points
                ],
            )
            conn.commit()

    def load_data(self, start_date: date, end_date: date, funds: list[str]) -> None:
        """Load data from start_date to end_date with local SQLite caching."""
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        logger.info(f"Loading historical data from {start_str} to {end_str}")

        for fund in funds:
            code = fund.split(":")[1] if ":" in fund else fund

            # 1. Try loading from SQLite cache
            cached_points = self._get_cached_prices(code, start_str, end_str)

            # Check coverage: count business days roughly or check if cached points exist
            # If we have cached data covering the period (e.g. at least 1 point per weekday range)
            needs_fetch = True
            if cached_points:
                first_cached = cached_points[0].date.strftime("%Y-%m-%d")
                last_cached = cached_points[-1].date.strftime("%Y-%m-%d")
                # If cached range covers requested start and end (within 4 days tolerance for weekend/holidays)
                start_diff = (
                    datetime.strptime(first_cached, "%Y-%m-%d").date() - start_date
                ).days
                end_diff = (
                    end_date - datetime.strptime(last_cached, "%Y-%m-%d").date()
                ).days
                if start_diff <= 4 and end_diff <= 4:
                    needs_fetch = False

            if not needs_fetch:
                logger.info(
                    f"Loaded {len(cached_points)} prices for {code} from local disk cache."
                )
                points_to_use = cached_points
            else:
                from src.core.models import AssetType
                from src.core.taxonomy import TaxonomyRegistry

                asset_type = TaxonomyRegistry.classify(code)
                logger.info(
                    f"Fetching historical data for {code} (Type: {asset_type.name})..."
                )

                try:
                    if asset_type in (
                        AssetType.TEFAS_FUND,
                        AssetType.BES_FUND,
                        AssetType.MONEY_MARKET,
                        AssetType.FIXED_INCOME,
                        AssetType.FOREIGN_EQUITY,
                    ) or (asset_type == AssetType.EQUITY and len(code) == 3):
                        fetched_points = self.tefas.get_fund_history(
                            code, start_date, end_date
                        )
                    elif asset_type == AssetType.EQUITY or asset_type == AssetType.IPO:
                        fetched_points = []
                        if self.bist:
                            fetched_points = self.bist.get_stock_history(
                                code, start_date, end_date
                            )
                        if (
                            not fetched_points
                            and self.ipo
                            and hasattr(self.ipo, "get_ipo_history")
                        ):
                            fetched_points = self.ipo.get_ipo_history(
                                code, start_date, end_date
                            )
                        if not fetched_points and not self.bist:
                            logger.warning(
                                f"No BIST/IPO adapter provided to fetch history for {code}"
                            )
                    elif asset_type == AssetType.GOLD:
                        fetched_points = self.gold.get_gold_history(
                            start_date, end_date
                        )
                    elif asset_type == AssetType.CURRENCY:
                        fetched_points = self.tcmb.get_exchange_rate_history(
                            code, start_date, end_date
                        )
                    else:
                        fetched_points = []

                    if fetched_points:
                        self._save_prices_to_cache(code, fetched_points)
                        logger.info(
                            f"Cached {len(fetched_points)} prices for {code} into local DB."
                        )
                        points_to_use = fetched_points
                    else:
                        points_to_use = cached_points
                except Exception as e:
                    logger.error(f"Failed to fetch history for {code}: {e}")
                    points_to_use = cached_points

            # Store in RAM structure
            for entry in points_to_use:
                dt = (
                    entry.date.strftime("%Y-%m-%d")
                    if isinstance(entry.date, date)
                    else str(entry.date)[:10]
                )
                if dt > end_str:
                    continue
                if dt not in self.price_history:
                    self.price_history[dt] = {}
                self.price_history[dt][fund] = entry.price
                self.price_history[dt][code] = entry.price

        # 2. Forward fill missing weekend/holiday dates
        self._forward_fill(start_date, end_date, funds)
        logger.info("Finished loading historical data.")

    def _forward_fill(self, start_date: date, end_date: date, funds: list[str]) -> None:
        """Fills missing weekend or holiday data with the last known price.

        Look-ahead bias protection: if simulation_end_date is set,
        forward fill stops at that date even if end_date is later.
        """
        fill_limit = end_date
        if self._simulation_end_date and self._simulation_end_date < end_date:
            fill_limit = self._simulation_end_date

        current_date = start_date
        last_prices = {}
        stale_counts = {}

        while current_date <= fill_limit:
            dt_str = current_date.strftime("%Y-%m-%d")
            if dt_str not in self.price_history:
                self.price_history[dt_str] = {}

            day_data = self.price_history[dt_str]

            for fund in funds:
                code = fund.split(":")[1] if ":" in fund else fund
                if fund in day_data:
                    last_prices[fund] = day_data[fund]
                    last_prices[code] = day_data[fund]
                    stale_counts[code] = 0
                elif fund in last_prices:
                    stale_counts[code] = stale_counts.get(code, 0) + 1
                    if stale_counts[code] <= self.max_forward_fill_days:
                        day_data[fund] = last_prices[fund]
                        day_data[code] = last_prices[code]
                    elif stale_counts[code] == self.max_forward_fill_days + 1:
                        logger.warning(
                            f"Asset {code} missing data for > {self.max_forward_fill_days} days. Marking as STALE (stopping forward fill)."
                        )

            current_date += timedelta(days=1)

    def get_price(self, asset_code: str, as_of_date: date) -> Decimal | None:
        """Get the price of an asset on a specific date.

        Look-ahead bias protection: returns None if as_of_date is
        beyond the configured simulation_end_date.
        """
        if self._simulation_end_date and as_of_date > self._simulation_end_date:
            logger.warning(
                f"Look-ahead bias blocked: {asset_code} @ {as_of_date} "
                f"(simulation ends {self._simulation_end_date})"
            )
            return None

        dt_str = as_of_date.strftime("%Y-%m-%d")
        if dt_str in self.price_history:
            return self.price_history[dt_str].get(asset_code)
        return None

    def get_volume(self, asset_code: str, as_of_date: date) -> float:
        """Get the actual historical volume for slippage modeling."""
        # For Phase 5.1 implementation, returning a placeholder until DB schema is updated
        # to include volume data.
        return 1_000_000.0
