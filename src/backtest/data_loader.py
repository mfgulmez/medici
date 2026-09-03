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

KNOWN_FUND_SPLITS: dict[str, list[tuple[date, Decimal]]] = {
    "TI3": [(date(2025, 1, 20), Decimal("10000.0"))]
}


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

        from src.persistence.corporate_action_repository import (
            CorporateActionRepository,
        )

        self.corp_repo = CorporateActionRepository(
            db_path=os.path.join(self.cache_dir, "medici.db")
        )
        self._splits: dict[str, list[tuple[date, Decimal]]] = (
            self.corp_repo.get_all_splits()
        )
        if not self._splits:
            self._splits = dict(KNOWN_FUND_SPLITS)

        # In-memory storage structure: date_str -> asset_code -> price

        self.price_history: dict[str, dict[str, Decimal]] = {}
        # In-memory storage structure: date_str -> asset_code -> volume
        self.volume_history: dict[str, dict[str, float]] = {}
        # Pre-sorted chronological index for fast O(log N) window slicing
        self._asset_dates: dict[str, list[date]] = {}
        self._asset_points: dict[str, list[PricePoint]] = {}
        # In-memory storage for indicators or macro conditions: date_str -> macro_key -> value
        self.macro_history: dict[str, dict[str, Decimal]] = {}
        # In-memory storage for historical CPI (TÜFE) records
        self.cpi_history: list[dict[str, typing.Any]] = []
        # In-memory storage for historical policy rate (date -> float decimal rate e.g. 0.50)
        self.policy_rate_history: list[tuple[date, float]] = []

        from src.market.bad_tick_filter import BadTickFilter

        self.bad_tick_filter = BadTickFilter()
        self.anomalies_detected: list[typing.Any] = []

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
                    volume INTEGER,
                    PRIMARY KEY (asset_code, date)
                )
            """)
            # Ensure volume column exists for legacy cache DBs
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(historical_prices)")
            columns = [row[1] for row in cursor.fetchall()]
            if "volume" not in columns:
                conn.execute("ALTER TABLE historical_prices ADD COLUMN volume INTEGER")
            # Purge corrupt sub-lira GLD prices caused by US holiday desynchronization
            conn.execute(
                "DELETE FROM historical_prices WHERE asset_code = 'GLD' AND CAST(price AS REAL) < 500.0"
            )
            conn.commit()

    def _get_cached_prices(
        self, asset_code: str, start_str: str, end_str: str
    ) -> list[PricePoint]:
        """Fetch cached price points from SQLite."""
        points = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT date, price, volume FROM historical_prices WHERE asset_code = ? AND date >= ? AND date <= ? ORDER BY date ASC",
                (asset_code, start_str, end_str),
            )
            rows = cursor.fetchall()
            for r_date, r_price, r_vol in rows:
                dt = datetime.strptime(r_date, "%Y-%m-%d").date()
                points.append(
                    PricePoint(
                        date=dt,
                        price=Decimal(r_price),
                        high=Decimal(r_price),
                        low=Decimal(r_price),
                        volume=int(r_vol) if r_vol is not None else None,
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
                "INSERT OR REPLACE INTO historical_prices (asset_code, date, price, volume) VALUES (?, ?, ?, ?)",
                [
                    (
                        asset_code,
                        p.date.strftime("%Y-%m-%d")
                        if isinstance(p.date, date)
                        else str(p.date)[:10],
                        str(p.price),
                        p.volume,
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

            # Run 3-Tier Dynamic & Statistical Bad-Tick Filter
            if points_to_use:
                from src.core.taxonomy import TaxonomyRegistry

                asset_type = TaxonomyRegistry.classify(code)
                points_to_use, detected_anoms = self.bad_tick_filter.clean_series(
                    code, asset_type, points_to_use
                )
                if detected_anoms:
                    self.anomalies_detected.extend(detected_anoms)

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

                if entry.volume is not None:
                    if dt not in self.volume_history:
                        self.volume_history[dt] = {}
                    vol_float = float(entry.volume)
                    self.volume_history[dt][fund] = vol_float
                    self.volume_history[dt][code] = vol_float

        # 2. Forward fill missing weekend/holiday dates
        self._forward_fill(start_date, end_date, funds)

        # 3. Load historical CPI series from persistence
        try:
            from src.persistence.cpi_repository import CPIHistoryRepository

            cpi_repo = CPIHistoryRepository(
                db_path=os.path.join(self.cache_dir, "medici.db")
            )
            self.cpi_history = cpi_repo.get_all_ordered()
            if self.cpi_history:
                logger.info(f"Loaded {len(self.cpi_history)} CPI inflation records.")
        except Exception as e_cpi:
            logger.debug(f"CPI history loading skipped: {e_cpi}")

        # 3b. Load historical policy rate series from persistence
        try:
            from src.persistence.policy_rate_repository import PolicyRateRepository

            policy_repo = getattr(self, "policy_repo", None) or PolicyRateRepository(
                db_path=os.path.join(self.cache_dir, "medici.db")
            )
            records = policy_repo.get_all_ordered()
            self.policy_rate_history = [
                (
                    datetime.strptime(str(r["date"])[:10], "%Y-%m-%d").date()
                    if isinstance(r["date"], str)
                    else r["date"],
                    float(r["policy_rate"]) / 100.0,
                )
                for r in records
                if r.get("policy_rate") is not None
            ]
            if self.policy_rate_history:
                logger.info(
                    f"Loaded {len(self.policy_rate_history)} policy rate records."
                )
        except Exception as e_pr:
            logger.debug(f"Policy rate history loading skipped: {e_pr}")

        # 4. Build chronological pre-sorted series for O(log N) window slicing
        self._build_asset_series()

        logger.info("Finished loading historical data.")

    def _build_asset_series(self) -> None:
        """Builds sorted date and PricePoint lists per asset for fast O(log N) lookups."""
        self._asset_dates = {}
        self._asset_points = {}

        sorted_dt_strs = sorted(self.price_history.keys())
        for dt_str in sorted_dt_strs:
            d = datetime.strptime(dt_str, "%Y-%m-%d").date()
            day_prices = self.price_history[dt_str]
            day_vols = self.volume_history.get(dt_str, {})
            for code, price in day_prices.items():
                if code not in self._asset_dates:
                    self._asset_dates[code] = []
                    self._asset_points[code] = []
                vol = day_vols.get(code)
                self._asset_dates[code].append(d)
                self._asset_points[code].append(
                    PricePoint(
                        date=d,
                        price=price,
                        high=price,
                        low=price,
                        volume=int(vol) if vol is not None else None,
                    )
                )

    def get_price_history_window(
        self, asset_code: str, end_date: date, limit: int = 30
    ) -> list[PricePoint]:
        """Fast O(log N) price history window retrieval using binary search on pre-sorted dates."""
        code = asset_code.split(":")[1] if ":" in asset_code else asset_code
        dates = self._asset_dates.get(asset_code) or self._asset_dates.get(code)
        points = self._asset_points.get(asset_code) or self._asset_points.get(code)
        if not dates or not points:
            return []

        # Effective max date respecting Look-ahead Bias guard
        effective_end = end_date
        if self._simulation_end_date and self._simulation_end_date < effective_end:
            effective_end = self._simulation_end_date

        import bisect

        idx = bisect.bisect_right(dates, effective_end)
        if idx == 0:
            return []

        start_idx = max(0, idx - limit)
        sub_points = points[start_idx:idx]

        # Apply split adjustment if needed relative to effective_end
        splits_dict = getattr(self, "_splits", None) or KNOWN_FUND_SPLITS
        if code in splits_dict:
            splits_for_asset = splits_dict[code]
            adjusted_points = []
            for pt in sub_points:
                p = pt.price
                for split_date, factor in splits_for_asset:
                    if effective_end >= split_date and pt.date < split_date:
                        p = (p / factor).quantize(Decimal("0.000001"))
                if p != pt.price:
                    adjusted_points.append(
                        PricePoint(
                            date=pt.date,
                            price=p,
                            high=p,
                            low=p,
                            volume=pt.volume,
                        )
                    )
                else:
                    adjusted_points.append(pt)
            return adjusted_points

        return list(sub_points)

    def _forward_fill(self, start_date: date, end_date: date, funds: list[str]) -> None:
        """Fills missing weekend or holiday data with the last known price and volume.

        Look-ahead bias protection: if simulation_end_date is set,
        forward fill stops at that date even if end_date is later.
        """
        fill_limit = end_date
        if self._simulation_end_date and self._simulation_end_date < end_date:
            fill_limit = self._simulation_end_date

        current_date = start_date
        last_prices = {}
        last_volumes = {}
        stale_counts = {}

        while current_date <= fill_limit:
            dt_str = current_date.strftime("%Y-%m-%d")
            if dt_str not in self.price_history:
                self.price_history[dt_str] = {}
            if dt_str not in self.volume_history:
                self.volume_history[dt_str] = {}

            day_data = self.price_history[dt_str]
            day_vols = self.volume_history[dt_str]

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

                # Maintain last volume
                if fund in day_vols:
                    last_volumes[fund] = day_vols[fund]
                    last_volumes[code] = day_vols[fund]
                elif (
                    fund in last_volumes
                    and stale_counts.get(code, 0) <= self.max_forward_fill_days
                ):
                    day_vols[fund] = last_volumes[fund]
                    day_vols[code] = last_volumes[code]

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

        dt_str = (
            as_of_date.isoformat()
            if isinstance(as_of_date, date)
            else str(as_of_date)[:10]
        )
        day_dict = self.price_history.get(dt_str)
        if day_dict is not None:
            return day_dict.get(asset_code)
        return None

    def get_adjusted_price(
        self, asset_code: str, as_of_date: date, relative_to: date | None = None
    ) -> Decimal | None:
        """Get the split-adjusted price of an asset on as_of_date relative to reference evaluation date.

        If relative_to >= split_date and as_of_date < split_date:
        pre-split prices are divided by split_factor so technical indicator calculation windows
        see a smooth, continuous price curve.
        """
        raw_p = self.get_price(asset_code, as_of_date)
        if raw_p is None:
            return None

        code = asset_code.split(":")[1] if ":" in asset_code else asset_code
        ref_date = relative_to or as_of_date
        splits_dict = getattr(self, "_splits", None) or KNOWN_FUND_SPLITS
        if code in splits_dict:
            for split_date, factor in splits_dict[code]:
                if ref_date >= split_date and as_of_date < split_date:
                    return (raw_p / factor).quantize(Decimal("0.000001"))

        return raw_p

    def get_volume(self, asset_code: str, as_of_date: date) -> float:
        """Get the actual historical volume for slippage modeling.

        Returns stored volume if available and > 0, otherwise defaults to 1_000_000.0.
        """
        if self._simulation_end_date and as_of_date > self._simulation_end_date:
            return 1_000_000.0

        dt_str = as_of_date.strftime("%Y-%m-%d")
        if dt_str in self.volume_history:
            vol = self.volume_history[dt_str].get(asset_code)
            if vol is not None and vol > 0:
                return vol
        return 1_000_000.0

    def get_cpi_index(self, as_of_date: date) -> float | None:
        """Returns linearly interpolated CPI index value for calendar date.

        Used for ex-post real return curve and real CAGR deflation.
        """
        if not self.cpi_history:
            return None

        ym = as_of_date.strftime("%Y-%m")

        target_idx = None
        for idx, r in enumerate(self.cpi_history):
            if r.get("year_month") == ym:
                target_idx = idx
                break

        if target_idx is None:
            if ym < str(self.cpi_history[0].get("year_month", "")):
                return float(self.cpi_history[0]["cpi_index"])
            return float(self.cpi_history[-1]["cpi_index"])

        current_cpi = float(self.cpi_history[target_idx]["cpi_index"])

        if target_idx + 1 < len(self.cpi_history):
            next_cpi = float(self.cpi_history[target_idx + 1]["cpi_index"])
            import calendar

            days_in_month = calendar.monthrange(as_of_date.year, as_of_date.month)[1]
            progress = (as_of_date.day - 1) / max(1, days_in_month)
            return current_cpi + progress * (next_cpi - current_cpi)

        return current_cpi

    def get_latest_published_cpi(
        self, as_of_date: date
    ) -> dict[str, typing.Any] | None:
        """Zero look-ahead query for trading signals and regime detection.

        Returns the most recently published CPI where release_date <= as_of_date.
        """
        dt_str = as_of_date.strftime("%Y-%m-%d")
        candidate = None
        for r in self.cpi_history:
            if str(r.get("release_date", "")) <= dt_str:
                candidate = r
            else:
                break
        return candidate

    def get_policy_rate(self, as_of_date: date, default_rate: float = 0.425) -> float:
        """Returns the prevailing annualized risk-free policy rate on as_of_date (as decimal, e.g. 0.50).

        Zero look-ahead protection: respects simulation_end_date and only looks up dates <= effective_date.
        """
        effective_date = as_of_date
        if self._simulation_end_date and effective_date > self._simulation_end_date:
            effective_date = self._simulation_end_date

        if not self.policy_rate_history:
            return default_rate

        import bisect

        dates = [item[0] for item in self.policy_rate_history]
        idx = bisect.bisect_right(dates, effective_date)
        if idx == 0:
            return self.policy_rate_history[0][1]
        return self.policy_rate_history[idx - 1][1]

    def get_aligned_policy_rates(
        self, dates: list[date], default_rate: float = 0.425
    ) -> typing.Any:
        """Returns 1D numpy array of annualized risk-free rates corresponding to each trading date."""
        import numpy as np

        return np.array(
            [self.get_policy_rate(d, default_rate=default_rate) for d in dates],
            dtype=float,
        )


from dataclasses import dataclass


@dataclass
class PreFlightReport:
    is_valid: bool
    total_assets_requested: int
    valid_assets_count: int
    missing_assets: list[str]
    coverage_details: dict[str, dict[str, typing.Any]]
    error_message: str | None = None


class PreFlightValidator:
    """Validates historical data completeness and integrity before backtest/optimization runs."""

    @staticmethod
    def validate_cache(
        data_loader: HistoricalDataLoader,
        assets: list[str],
        start_date: date,
        end_date: date,
        min_required_bars: int = 10,
    ) -> PreFlightReport:
        missing: list[str] = []
        coverage: dict[str, dict[str, typing.Any]] = {}

        for sym in assets:
            code = sym.split(":")[1] if ":" in sym else sym
            count = 0
            if os.path.exists(data_loader.db_path):
                try:
                    with sqlite3.connect(data_loader.db_path) as conn:
                        cur = conn.cursor()
                        cur.execute(
                            "SELECT COUNT(*) FROM historical_prices WHERE asset_code = ? AND date >= ? AND date <= ?",
                            (code, start_date.isoformat(), end_date.isoformat()),
                        )
                        row = cur.fetchone()
                        if row:
                            count = row[0]
                except Exception as e:
                    logger.warning(f"Error checking cache for {code}: {e}")

            coverage[code] = {
                "bar_count": count,
                "is_sufficient": count >= min_required_bars,
            }
            if count < min_required_bars:
                missing.append(code)

        is_valid = len(missing) == 0
        error_msg = (
            f"Pre-flight cache check failed: {len(missing)} asset(s) have insufficient historical data: {missing}. "
            "Please sync historical prices before running backtests or optimizations."
            if not is_valid
            else None
        )

        return PreFlightReport(
            is_valid=is_valid,
            total_assets_requested=len(assets),
            valid_assets_count=len(assets) - len(missing),
            missing_assets=missing,
            coverage_details=coverage,
            error_message=error_msg,
        )
