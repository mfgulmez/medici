import logging
import typing
from datetime import date
from decimal import Decimal

import httpx
import pandas as pd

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
            except Exception:
                pass

        # If it's not found in IsYatirim bulk data and not a known index, it's an invalid or unlisted symbol.
        # We don't fall back to other sources to prevent HTTP 404 spam.
        return Decimal("0")

    def get_stock_history(self, symbol: str, start_date: date | str, end_date: date | str) -> list[typing.Any]:
        """Fetch historical adjusted prices for a BIST stock using yfinance."""
        import yfinance as yf

        from src.core.models import PricePoint

        sym = symbol.strip().upper().replace(".IS", "")
        if sym in ("GLD", "USD", "EUR", "TRY", "GOLD", "CASH", "DEPOSIT"):
            return []

        yf_symbol = f"{sym}.IS"

        start_str = (
            start_date.strftime("%Y-%m-%d")
            if isinstance(start_date, date)
            else start_date
        )

        # yfinance end date is exclusive, so we add 1 day to fetch up to end_date
        if isinstance(end_date, date):
            import datetime

            end_date_yf = end_date + datetime.timedelta(days=1)
            end_str = end_date_yf.strftime("%Y-%m-%d")
        else:
            end_str = end_date

        try:
            df = yf.download(yf_symbol, start=start_str, end=end_str, progress=False)
            if df.empty:
                return []

            points = []
            for index, row in df.iterrows():
                adj_close = None
                if "Adj Close" in df.columns:
                    adj_close = row["Adj Close"]
                elif "Close" in df.columns:
                    adj_close = row["Close"]

                high = row["High"] if "High" in df.columns else adj_close
                low = row["Low"] if "Low" in df.columns else adj_close

                # Handle multi-level columns in recent yfinance versions
                if hasattr(adj_close, "iloc"):
                    adj_close = typing.cast(typing.Any, adj_close).iloc[0]
                    high = typing.cast(typing.Any, high).iloc[0] if hasattr(high, "iloc") else high
                    low = typing.cast(typing.Any, low).iloc[0] if hasattr(low, "iloc") else low

                if adj_close is None or pd.isna(adj_close):
                    continue

                dt = index.date() if hasattr(index, "date") else index

                high_val = float(high) if high is not None else float(adj_close)
                low_val = float(low) if low is not None else float(adj_close)

                points.append(
                    PricePoint(
                        date=dt,
                        price=Decimal(str(float(adj_close))).quantize(
                            Decimal("0.0001")
                        ),
                        high=Decimal(str(high_val)).quantize(Decimal("0.0001")),
                        low=Decimal(str(low_val)).quantize(Decimal("0.0001")),
                    )
                )
            return points
        except Exception as e:
            logger.error(f"[BISTAdapter] Failed to fetch history for {yf_symbol}: {e}")
            return []
