import logging
import time
import typing
from datetime import date
from decimal import Decimal

import pandas as pd

from src.core.exceptions import DataFetchError
from src.core.models import PricePoint

try:
    from pytefas import Crawler
except ImportError:
    Crawler = None

logger = logging.getLogger(__name__)


class TEFASAdapter:
    """Fetches mutual fund prices and history from TEFAS via pytefas / FonAnaliz."""

    def get_fund_price(self, fund_code: str, target_date: date | None = None) -> Decimal:
        """Fetch price for a single fund code (latest or as of target_date)."""
        if Crawler is None:
            raise DataFetchError("pytefas is not installed")

        try:
            c = Crawler()
            target = target_date or date.today()
            import datetime

            start = target - datetime.timedelta(days=7)

            data = c.fetch(
                start=start.strftime("%Y-%m-%d"),
                end=target.strftime("%Y-%m-%d"),
                fund_code=fund_code.upper(),
            )

            if data is None or data.empty:
                raise DataFetchError(f"No TEFAS data found for {fund_code}")

            if "date" in data.columns:
                latest_date = data["date"].max()
                data = data[data["date"] == latest_date]

            latest_row = data.iloc[-1]
            return Decimal(str(latest_row["price"]))
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(
                f"Failed to fetch TEFAS price for {fund_code}: {e}"
            ) from e

    def get_fund_history(
        self,
        fund_code: str,
        start_date: date,
        end_date: date,
        kind: str | None = None,
    ) -> list[PricePoint]:
        """Get historical NAV data for a fund with fail-fast probe and exact kind support."""
        if Crawler is None:
            raise DataFetchError("pytefas is not installed")

        if not fund_code or len(fund_code.strip()) != 3:
            return []

        code_upper = fund_code.strip().upper()
        c = Crawler()

        # 1. Resolve kind if not provided using a fast probe on recent 7 days
        known_kind = kind
        if not known_kind:
            import datetime

            probe_start = (end_date - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
            probe_end = end_date.strftime("%Y-%m-%d")
            for k in ["YAT", "EMK", "BYF"]:
                try:
                    probe_df = c.fetch(
                        start=probe_start, end=probe_end, fund_code=code_upper, kind=k
                    )
                    if probe_df is not None and not probe_df.empty:
                        known_kind = k
                        break
                except Exception as probe_err:
                    logger.debug(
                        f"TEFAS probe for {code_upper} ({k}) failed: {probe_err}"
                    )

            if not known_kind:
                logger.info(
                    f"TEFAS fast probe found no fund matching {code_upper}. Skipping historical fetch."
                )
                return []

        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        logger.info(
            f"Fetching TEFAS history for {code_upper} (kind={known_kind}): {start_str} to {end_str}"
        )

        try:
            df = c.fetch(
                start=start_str, end=end_str, fund_code=code_upper, kind=known_kind
            )
            if df is None or df.empty:
                return []

            df = df.drop_duplicates(subset=["date"]).sort_values("date")

            history: list[PricePoint] = []
            for _, row in df.iterrows():
                row_date = row["date"]
                if hasattr(row_date, "date"):
                    d = row_date.date()
                elif isinstance(row_date, str):
                    d = date.fromisoformat(row_date)
                else:
                    d = row_date

                history.append(PricePoint(date=d, price=Decimal(str(row["price"]))))
            return history
        except Exception as e:
            logger.warning(f"Failed to fetch TEFAS history for {code_upper}: {e}")
            return []

    def get_all_fund_prices(self) -> dict[str, dict[str, typing.Any]]:
        """Fetch ALL TEFAS funds in bulk (concurrent API calls per kind)."""
        if Crawler is None:
            raise DataFetchError("pytefas is not installed")

        import datetime
        from concurrent.futures import ThreadPoolExecutor, as_completed

        target = date.today()
        start = target - datetime.timedelta(days=7)
        start_str = start.strftime("%Y-%m-%d")
        end_str = target.strftime("%Y-%m-%d")

        all_funds = {}

        def _fetch_kind(kind: str) -> list[tuple[str, dict[typing.Any, typing.Any]]]:
            results: list[tuple[str, dict[typing.Any, typing.Any]]] = []
            try:
                c = Crawler()
                data = c.fetch(start=start_str, end=end_str, kind=kind)
                if data is None or data.empty:
                    return results

                if "date" in data.columns:
                    latest_date = data["date"].max()
                    data = data[data["date"] == latest_date]

                for _, row in data.iterrows():
                    code = row.get("fund_code", "")
                    if not code:
                        continue
                    results.append(
                        (
                            code,
                            {
                                "price": Decimal(str(row.get("price", 0))),
                                "name": row.get("fund_name", ""),
                                "kind": kind,
                            },
                        )
                    )
            except Exception as e:
                logger.error(f"Error fetching TEFAS bulk data for kind={kind}: {e}")
            return results

        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                executor.submit(_fetch_kind, kind): kind
                for kind in ["YAT", "EMK", "BYF"]
            }
            for future in as_completed(futures):
                for code, info in future.result():
                    all_funds[code] = info

        return all_funds

    def get_fund_valor(self, fund_code: str) -> dict[str, int]:
        """Fetch fund valör (buy/sell settlement days T+X) from TEFAS FonAnaliz detail page."""
        import re

        import httpx

        try:
            from bs4 import BeautifulSoup
            has_bs4 = True
        except ImportError:
            has_bs4 = False

        default_result = {"buy_valor_days": 1, "sell_valor_days": 2}
        if len(fund_code) != 3:
            return default_result
        if not has_bs4:
            return default_result

        url = f"https://www.tefas.gov.tr/tr/fon-detayli-analiz/{fund_code.upper()}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        try:
            with httpx.Client(timeout=10.0, headers=headers) as client:
                resp = client.get(url, follow_redirects=True)
                if resp.status_code != 200:
                    return default_result

                soup = BeautifulSoup(resp.text, "html.parser")
                buy_val = 1
                sell_val = 2

                for li in soup.find_all("li"):
                    text = li.get_text()
                    if "Alış Valörü" in text:
                        m = re.search(r"(\d+)", text)
                        if m:
                            buy_val = int(m.group(1))
                    elif "Satış Valörü" in text:
                        m = re.search(r"(\d+)", text)
                        if m:
                            sell_val = int(m.group(1))

                return {"buy_valor_days": buy_val, "sell_valor_days": sell_val}
        except Exception as e:
            logger.warning(f"Error fetching TEFAS valör for {fund_code}: {e}")
            return default_result
