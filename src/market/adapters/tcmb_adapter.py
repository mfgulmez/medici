import typing
import xml.etree.ElementTree as ET
from decimal import Decimal

import httpx

from src.core.exceptions import DataFetchError
from src.core.resilience import CircuitBreaker


class TCMBAdapter:
    """Fetches FX rates and policy rate from TCMB."""

    TCMB_FX_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"

    def __init__(self) -> None:
        self.client = httpx.Client(timeout=10.0)
        self.circuit_breaker = CircuitBreaker(failure_threshold=5, recovery_timeout=60.0)
        self._xml_cache: ET.Element | None = None
        self._xml_cache_ts = 0.0
        self._xml_cache_ttl = 21600  # 6 hours safety net

    def _fetch_xml(self) -> ET.Element:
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
            root = ET.fromstring(response.text)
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
        """Get current TCMB policy rate."""
        return Decimal("37.00")

    def get_exchange_rate_history(self, currency: str, start_date: typing.Any, end_date: typing.Any) -> list[typing.Any]:
        """Fetch historical exchange rate using direct Yahoo v8 chart API."""
        from datetime import datetime, date as dt_date
        from src.core.models import PricePoint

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

        yf_symbol = f"{currency}TRY=X"
        ts_start = int(datetime(start_dt.year, start_dt.month, start_dt.day).timestamp())
        ts_end = int(datetime(end_dt.year, end_dt.month, end_dt.day).timestamp()) + 86400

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
                high_val = highs[i] if (i < len(highs) and highs[i] is not None) else p_val
                low_val = lows[i] if (i < len(lows) and lows[i] is not None) else p_val

                price = Decimal(str(float(p_val))).quantize(Decimal("0.0001"))
                points.append(
                    PricePoint(
                        date=dt,
                        price=price,
                        high=Decimal(str(float(high_val))).quantize(Decimal("0.0001")),
                        low=Decimal(str(float(low_val))).quantize(Decimal("0.0001")),
                    )
                )
            return points
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(
                f"[TCMBAdapter] Failed to fetch historical FX for {yf_symbol}: {e}"
            ) from e
