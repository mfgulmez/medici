import logging
import typing
from datetime import date as dt_date
from datetime import datetime
from decimal import Decimal
from xml.etree.ElementTree import Element

import defusedxml.ElementTree as ET
import httpx

from src.core.exceptions import DataFetchError
from src.core.models import PricePoint
from src.core.resilience import CircuitBreaker

logger = logging.getLogger(__name__)


class TCMBAdapter:
    """Fetches FX rates and policy rate from TCMB."""

    TCMB_FX_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"

    def __init__(self) -> None:
        self.client = httpx.Client(
            timeout=10.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            },
        )
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5, recovery_timeout=60.0
        )
        self._xml_cache: Element | None = None
        self._xml_cache_ts = 0.0
        self._xml_cache_ttl = 21600  # 6 hours safety net

    def _fetch_xml(self) -> Element:
        """Fetch and parse the TCMB XML once with in-memory caching."""

        import time

        now = time.time()
        if (
            self._xml_cache is not None
            and (now - self._xml_cache_ts) < self._xml_cache_ttl
        ):
            return self._xml_cache

        with self.circuit_breaker.guard():
            response = self.client.get(self.TCMB_FX_URL)
            response.raise_for_status()
            root = typing.cast(Element, ET.fromstring(response.text))
            self._xml_cache = root
            self._xml_cache_ts = now
            return root

    def get_exchange_rate(self, currency: str = "USD") -> Decimal:
        """Get current exchange rate for currency against TRY."""
        try:
            root = self._fetch_xml()

            for curr_elem in root.findall("Currency"):
                if curr_elem.get("CurrencyCode") == currency:
                    selling = curr_elem.find("ForexSelling")
                    if selling is not None and selling.text:
                        return Decimal(selling.text)

                    banknote = curr_elem.find("BanknoteSelling")
                    if banknote is not None and banknote.text:
                        return Decimal(banknote.text)

            raise DataFetchError(f"Currency {currency} not found in TCMB data")
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(
                f"Failed to fetch TCMB exchange rate for {currency}: {e}"
            ) from e

    def get_all_exchange_rates(self) -> dict[str, Decimal]:
        """Get all exchange rates from TCMB in a single HTTP call."""
        try:
            root = self._fetch_xml()
            rates = {}

            for curr_elem in root.findall("Currency"):
                code = curr_elem.get("CurrencyCode")
                if not code:
                    continue

                # Try ForexSelling first, then BanknoteSelling
                selling = curr_elem.find("ForexSelling")
                if selling is not None and selling.text and selling.text.strip():
                    rates[code] = Decimal(selling.text)
                    continue

                banknote = curr_elem.find("BanknoteSelling")
                if banknote is not None and banknote.text and banknote.text.strip():
                    rates[code] = Decimal(banknote.text)

            return rates
        except Exception as e:
            raise DataFetchError(f"Failed to fetch TCMB exchange rates: {e}") from e

    def get_policy_rate(self) -> Decimal:
        """Get current TCMB policy rate from repository with graceful fallback."""
        try:
            from src.persistence.policy_rate_repository import PolicyRateRepository

            repo = PolicyRateRepository()
            rate = repo.get_latest_rate()
            if rate is not None:
                return Decimal(str(rate))
        except Exception as e:
            logger.debug(f"Failed to load latest policy rate from repository: {e}")

        import os

        fallback_val = os.getenv("MEDICI_RISK_FREE_RATE", "42.50")
        try:
            f_rate = float(fallback_val)
            if f_rate < 1.0:
                f_rate = f_rate * 100.0
            return Decimal(str(f_rate))
        except Exception:
            return Decimal("42.50")

    def _fetch_yahoo_series(
        self, symbol: str, ts_start: int, ts_end: int
    ) -> dict[dt_date, float]:
        """Fetch closing price series for a symbol from Yahoo Finance API."""
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={ts_start}&period2={ts_end}&interval=1d"
        try:
            resp = self.client.get(url, timeout=10.0)
            if resp.status_code != 200:
                return {}
            data = resp.json()
            result_list = data.get("chart", {}).get("result")
            if not result_list:
                return {}
            res = result_list[0]
            timestamps = res.get("timestamp", [])
            indicators = res.get("indicators", {})
            adjclose_list = indicators.get("adjclose", [{}])[0].get("adjclose", [])
            closes = indicators.get("quote", [{}])[0].get("close", [])

            series = {}
            for i, ts in enumerate(timestamps):
                p_val = None
                if i < len(adjclose_list) and adjclose_list[i] is not None:
                    p_val = adjclose_list[i]
                elif i < len(closes) and closes[i] is not None:
                    p_val = closes[i]

                if p_val and p_val > 0:
                    dt = datetime.fromtimestamp(ts).date()
                    series[dt] = float(p_val)
            return series
        except Exception as e:
            logger.warning(
                f"[TCMBAdapter] Failed to fetch Yahoo series for {symbol}: {e}"
            )
            return {}

    def get_exchange_rate_history(
        self, currency: str, start_date: typing.Any, end_date: typing.Any
    ) -> list[PricePoint]:
        """Fetch historical exchange rate using Yahoo v8 chart API (direct or cross-rate)."""
        curr_upper = currency.upper().strip()
        if curr_upper in ("TRY", "TL"):
            return []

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

        try:
            # 1. Try direct symbol {curr}TRY=X (USD, EUR, GBP, CHF, etc.)
            direct_map = self._fetch_yahoo_series(
                f"{curr_upper}TRY=X", ts_start, ts_end
            )
            if direct_map:
                points = []
                for dt in sorted(direct_map.keys()):
                    price = Decimal(str(direct_map[dt])).quantize(Decimal("0.0001"))
                    points.append(
                        PricePoint(date=dt, price=price, high=price, low=price)
                    )
                return points

            # 2. Calculate cross-rate using USD/TRY (USDTRY=X)
            usd_try_map = self._fetch_yahoo_series("USDTRY=X", ts_start, ts_end)
            if not usd_try_map:
                return []

            # Try USD{curr}=X (JPY, CAD, AUD, DKK, SEK, NOK, SAR, RUB, etc.)
            usd_curr_map = self._fetch_yahoo_series(
                f"USD{curr_upper}=X", ts_start, ts_end
            )
            if usd_curr_map:
                common_dates = sorted(
                    set(usd_try_map.keys()).intersection(usd_curr_map.keys())
                )
                points = []
                for dt in common_dates:
                    if usd_curr_map[dt] > 0:
                        val = usd_try_map[dt] / usd_curr_map[dt]
                        price = Decimal(str(val)).quantize(Decimal("0.0001"))
                        points.append(
                            PricePoint(date=dt, price=price, high=price, low=price)
                        )
                return points

            # Try {curr}USD=X
            curr_usd_map = self._fetch_yahoo_series(
                f"{curr_upper}USD=X", ts_start, ts_end
            )
            if curr_usd_map:
                common_dates = sorted(
                    set(usd_try_map.keys()).intersection(curr_usd_map.keys())
                )
                points = []
                for dt in common_dates:
                    val = curr_usd_map[dt] * usd_try_map[dt]
                    price = Decimal(str(val)).quantize(Decimal("0.0001"))
                    points.append(
                        PricePoint(date=dt, price=price, high=price, low=price)
                    )
                return points

            return []
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(
                f"[TCMBAdapter] Failed to fetch historical FX for {curr_upper}: {e}"
            ) from e
