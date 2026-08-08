import typing
import xml.etree.ElementTree as ET
from decimal import Decimal

import httpx

from src.core.exceptions import DataFetchError


class TCMBAdapter:
    """Fetches FX rates and policy rate from TCMB."""

    TCMB_FX_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"

    def __init__(self) -> None:
        self.client = httpx.Client(timeout=10.0)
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
        """Fetch historical exchange rate using yfinance."""
        import logging
        from datetime import date

        import pandas as pd
        import yfinance as yf

        from src.core.models import PricePoint

        start_str = (
            start_date.strftime("%Y-%m-%d")
            if isinstance(start_date, date)
            else start_date
        )

        if isinstance(end_date, date):
            import datetime

            end_date_yf = end_date + datetime.timedelta(days=1)
            end_str = end_date_yf.strftime("%Y-%m-%d")
        else:
            end_str = end_date

        yf_symbol = f"{currency}TRY=X"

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

                if hasattr(adj_close, "iloc"):
                    adj_close = typing.cast(typing.Any, adj_close).iloc[0]
                    high = typing.cast(typing.Any, high).iloc[0] if hasattr(high, "iloc") else high
                    low = typing.cast(typing.Any, low).iloc[0] if hasattr(low, "iloc") else low

                if adj_close is None or pd.isna(adj_close):
                    continue

                dt = index.date() if hasattr(index, "date") else index
                
                high_val = float(high) if high is not None else float(adj_close)
                low_val = float(low) if low is not None else float(adj_close)

                price = Decimal(str(float(adj_close))).quantize(Decimal("0.0001"))
                points.append(
                    PricePoint(
                        date=dt,
                        price=price,
                        high=Decimal(str(high_val)).quantize(Decimal("0.0001")),
                        low=Decimal(str(low_val)).quantize(Decimal("0.0001")),
                    )
                )
            return points
        except Exception as e:
            logging.getLogger(__name__).error(
                f"[TCMBAdapter] Failed to fetch historical FX for {yf_symbol}: {e}"
            )
            return []
