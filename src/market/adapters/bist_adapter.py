import logging
import typing
from datetime import date
from decimal import Decimal

import httpx

from src.core.resilience import CircuitBreaker

logger = logging.getLogger(__name__)


class BISTAdapter:
    """
    Fetches real-time prices for BIST equity stocks and IPO shares (e.g., 'METEN', 'THYAO', 'GARAN').
    Supports multiple fallbacks: Yahoo Finance API, Google Finance, and Bigpara.
    """

    def __init__(self) -> None:
        # Silence httpx INFO logs globally
        logging.getLogger("httpx").setLevel(logging.WARNING)

        self.client = httpx.Client(
            timeout=6.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            },
        )
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5, recovery_timeout=60.0
        )
        self._price_cache: dict[str, tuple[Decimal, float]] = {}
        self._cache_ttl = 60  # 1 minute cache
        self._bulk_last_fetch: float = 0.0

    def _refresh_bulk_data(self) -> None:
        import time

        now = time.time()
        if (
            hasattr(self, "_bulk_last_fetch")
            and (now - self._bulk_last_fetch) < self._cache_ttl
        ):
            return

        try:
            url = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/TumHisseSenetleri"
            with self.circuit_breaker.guard():
                resp = self.client.get(url, timeout=10.0)
                if resp.status_code == 200:
                    data = resp.json()
                    count = 0
                    if not hasattr(self, "_bulk_details_cache"):
                        self._bulk_details_cache: dict[str, dict[str, typing.Any]] = {}
                    for item in data:
                        sym = item.get("symbol")
                        if sym:
                            price = item.get("last") or item.get("dayClose")
                            if price and float(price) > 0:
                                self._price_cache[sym] = (Decimal(str(price)), now)
                                self._bulk_details_cache[sym] = item
                                count += 1
                    self._bulk_last_fetch = now
                    logger.info(
                        f"[BISTAdapter] Bulk refreshed {count} BIST stocks from IsYatirim JSON."
                    )
        except Exception as e:
            logger.error(f"[BISTAdapter] Bulk refresh failed: {e}")

    def get_stock_details(self, symbol: str) -> dict[str, typing.Any]:
        """Fetch full details for a BIST stock from cached data."""
        if not symbol:
            return {}
        sym = symbol.strip().upper().replace(".IS", "")
        self._refresh_bulk_data()
        if hasattr(self, "_bulk_details_cache"):
            return self._bulk_details_cache.get(sym, {})
        return {}

    def get_stock_price(self, symbol: str) -> Decimal:
        """Fetch current trading price for a BIST stock or IPO asset."""
        import time

        if not symbol:
            return Decimal("0")

        sym = symbol.strip().upper().replace(".IS", "")
        if (
            sym in ("GLD", "USD", "EUR", "TRY", "GOLD", "CASH", "DEPOSIT")
            or len(sym) < 3
        ):
            return Decimal("0")

        # Refesh bulk cache first (doesn't hit network if TTL is valid)
        if sym != "XU100":  # XU100 isn't in bulk API, we'll fetch it via Yahoo
            self._refresh_bulk_data()

        now = time.time()

        if sym in self._price_cache:
            price, ts = self._price_cache[sym]
            if (now - ts) < self._cache_ttl:
                return price

        # Only allow Yahoo fallback for specific known non-bulk symbols like indices
        if sym == "XU100":
            try:
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}.IS"
                resp = self.client.get(url)
                if resp.status_code == 200:
                    meta = resp.json()["chart"]["result"][0]["meta"]
                    price = meta.get("regularMarketPrice") or meta.get(
                        "chartPreviousClose"
                    )
                    if price and float(price) > 0:
                        val = Decimal(str(price))
                        self._price_cache[sym] = (val, now)
                        return val
            except Exception as _e:
                pass

        # If it's not found in IsYatirim bulk data and not a known index, it's an invalid or unlisted symbol.
        # We don't fall back to other sources to prevent HTTP 404 spam.
        return Decimal("0")

    def get_stock_history(
        self, symbol: str, start_date: date | str, end_date: date | str
    ) -> list[typing.Any]:
        """Fetch historical adjusted prices for a BIST stock using direct Yahoo v8 chart API."""
        from datetime import date as dt_date
        from datetime import datetime

        from src.core.models import PricePoint

        sym = symbol.strip().upper().replace(".IS", "")
        if sym in ("GLD", "USD", "EUR", "TRY", "GOLD", "CASH", "DEPOSIT"):
            return []

        yf_symbol = f"{sym}.IS"

        start_dt = (
            start_date
            if isinstance(start_date, dt_date)
            else dt_date.fromisoformat(str(start_date)[:10])
        )
        end_dt = (
            end_date
            if isinstance(end_date, dt_date)
            else dt_date.fromisoformat(str(end_date)[:10])
        )

        ts_start = int(
            datetime(start_dt.year, start_dt.month, start_dt.day).timestamp()
        )
        ts_end = (
            int(datetime(end_dt.year, end_dt.month, end_dt.day).timestamp()) + 86400
        )

        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yf_symbol}?period1={ts_start}&period2={ts_end}&interval=1d"

        try:
            resp = self.client.get(url, timeout=10.0)
            if resp.status_code != 200:
                return []
            data = resp.json()
            result_list = data.get("chart", {}).get("result")
            if not result_list:
                return []

            res = result_list[0]
            timestamps = res.get("timestamp", [])
            indicators = res.get("indicators", {})
            quote = indicators.get("quote", [{}])[0]
            adjclose_list = indicators.get("adjclose", [{}])[0].get("adjclose", [])
            closes = quote.get("close", [])
            highs = quote.get("high", [])
            lows = quote.get("low", [])
            volumes = quote.get("volume", [])

            points = []
            for i, ts in enumerate(timestamps):
                p_val = None
                if i < len(adjclose_list) and adjclose_list[i] is not None:
                    p_val = adjclose_list[i]
                elif i < len(closes) and closes[i] is not None:
                    p_val = closes[i]

                if p_val is None or p_val <= 0:
                    continue

                dt = datetime.fromtimestamp(ts).date()
                high_val = (
                    highs[i] if (i < len(highs) and highs[i] is not None) else p_val
                )
                low_val = lows[i] if (i < len(lows) and lows[i] is not None) else p_val
                vol_val = (
                    int(volumes[i])
                    if (i < len(volumes) and volumes[i] is not None and volumes[i] > 0)
                    else None
                )

                points.append(
                    PricePoint(
                        date=dt,
                        price=Decimal(str(float(p_val))).quantize(Decimal("0.0001")),
                        high=Decimal(str(float(high_val))).quantize(Decimal("0.0001")),
                        low=Decimal(str(float(low_val))).quantize(Decimal("0.0001")),
                        volume=vol_val,
                    )
                )
            return points
        except Exception as e:
            logger.error(f"[BISTAdapter] Failed to fetch history for {yf_symbol}: {e}")
            return []
