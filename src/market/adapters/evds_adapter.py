import logging
import os
import typing
from datetime import date, datetime

import httpx

from src.core.exceptions import DataFetchError
from src.core.resilience import CircuitBreaker

logger = logging.getLogger(__name__)


class EVDSAdapter:
    """HTTP client for TCMB EVDS (Elektronik Veri Dağıtım Sistemi) REST API.

    Fetches macroeconomic time-series, specifically monthly CPI (TÜFE, 2003=100)
    series 'TP.FG.J0'.
    """

    BASE_URL = "https://evds2.tcmb.gov.tr/service/evds/"
    CPI_SERIES_CODE = "TP.FG.J0"

    def __init__(
        self,
        api_key: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("EVDS_API_KEY", "")
        self.client = client or httpx.Client(
            timeout=15.0,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            },
        )
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5, recovery_timeout=60.0
        )

    def _format_evds_date(self, d: date) -> str:
        """Format date to EVDS format: DD-MM-YYYY."""
        return d.strftime("%d-%m-%Y")

    def _normalize_year_month(self, raw_date: str) -> str:
        """Normalize various EVDS date strings ('2024-1', '2024-01', '01-2024') to standard 'YYYY-MM'."""
        raw = raw_date.strip()
        if "-" in raw:
            parts = raw.split("-")
            if len(parts) == 2:
                if len(parts[0]) == 4:
                    return f"{parts[0]}-{int(parts[1]):02d}"
                elif len(parts[1]) == 4:
                    return f"{parts[1]}-{int(parts[0]):02d}"
        return raw

    def _calculate_release_date(self, year_month: str) -> str:
        """Calculate official TÜİK release date (typically 3rd calendar day of month M+1)."""
        try:
            parts = year_month.split("-")
            year = int(parts[0])
            month = int(parts[1])

            if month == 12:
                next_year = year + 1
                next_month = 1
            else:
                next_year = year
                next_month = month + 1

            return date(next_year, next_month, 3).strftime("%Y-%m-%d")
        except Exception:
            return f"{year_month}-28"

    def fetch_cpi_history(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[dict[str, typing.Any]]:
        """Fetch monthly CPI index (TP.FG.J0) from TCMB EVDS API.

        Returns list of structured dicts containing:
        - 'year_month': 'YYYY-MM'
        - 'cpi_index': float
        - 'mom_rate': float | None (monthly % change)
        - 'yoy_rate': float | None (annual % change)
        - 'release_date': 'YYYY-MM-DD'
        """
        if not self.api_key:
            logger.warning("EVDS API key is missing. Dynamic inflation fetch skipped.")
            return []

        start = start_date or date(2010, 1, 1)
        end = end_date or datetime.now().date()

        start_str = self._format_evds_date(start)
        end_str = self._format_evds_date(end)

        url = (
            f"{self.BASE_URL}series={self.CPI_SERIES_CODE}"
            f"&startDate={start_str}&endDate={end_str}&type=json&key={self.api_key}"
        )

        try:
            with self.circuit_breaker.guard():
                resp = self.client.get(url)
                if resp.status_code == 403 or resp.status_code == 401:
                    raise DataFetchError(f"TCMB EVDS authentication failed: HTTP {resp.status_code}")
                resp.raise_for_status()
                data = resp.json()

            items = data.get("items", [])
            if not items and isinstance(data, list):
                items = data

            clean_records: list[dict[str, typing.Any]] = []
            parsed_series: list[tuple[str, float]] = []

            for it in items:
                raw_tarih = it.get("Tarih")
                raw_val = it.get("TP_FG_J0") or it.get("TP.FG.J0")

                if not raw_tarih or raw_val is None:
                    continue

                val_str = str(raw_val).replace(",", ".").strip()
                try:
                    cpi_val = float(val_str)
                except ValueError:
                    continue

                ym = self._normalize_year_month(str(raw_tarih))
                parsed_series.append((ym, cpi_val))

            # Sort chronologically by year_month
            parsed_series.sort(key=lambda x: x[0])

            # Compute MoM and YoY rates
            for i, (ym, cpi_val) in enumerate(parsed_series):
                mom_rate: float | None = None
                if i > 0 and parsed_series[i - 1][1] > 0:
                    mom_rate = (cpi_val / parsed_series[i - 1][1]) - 1.0

                yoy_rate: float | None = None
                if i >= 12 and parsed_series[i - 12][1] > 0:
                    yoy_rate = (cpi_val / parsed_series[i - 12][1]) - 1.0

                rel_date = self._calculate_release_date(ym)

                clean_records.append(
                    {
                        "year_month": ym,
                        "cpi_index": cpi_val,
                        "mom_rate": round(mom_rate, 6) if mom_rate is not None else None,
                        "yoy_rate": round(yoy_rate, 6) if yoy_rate is not None else None,
                        "release_date": rel_date,
                    }
                )

            return clean_records

        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            logger.error(f"[EVDSAdapter] Failed to fetch CPI history from EVDS: {e}")
            return []
