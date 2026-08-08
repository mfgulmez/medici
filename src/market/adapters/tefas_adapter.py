import typing
import logging
from datetime import date
from decimal import Decimal

import requests
import requests.api

from src.core.exceptions import DataFetchError
from src.core.models import PricePoint

old_session_request = requests.Session.request


def new_session_request(self: requests.Session, method: str, url: str, **kwargs: typing.Any) -> requests.Response:
    kwargs.setdefault("timeout", 5.0)
    return old_session_request(self, method, url, **kwargs)


setattr(requests.Session, "request", new_session_request)

old_api_request = requests.api.request


def new_api_request(method: str, url: str, **kwargs: typing.Any) -> requests.Response:
    kwargs.setdefault("timeout", 5.0)
    return old_api_request(method, url, **kwargs)


setattr(requests.api, "request", new_api_request)
setattr(requests, "request", new_api_request)

logger = logging.getLogger(__name__)

try:
    from pytefas import Crawler
except ImportError:
    Crawler = None


class TEFASAdapter:
    """Fetches mutual fund NAV data from TEFAS."""

    def __init__(self) -> None:
        if Crawler is None:
            logger.warning("pytefas is not installed. TEFASAdapter will fail on fetch.")

    def get_fund_price(
        self, fund_code: str, target_date: date | None = None
    ) -> Decimal:
        """Get the latest NAV for a fund. If date is None, gets the latest available within the last 7 days."""
        if Crawler is None:
            raise DataFetchError("pytefas is not installed")

        import datetime

        target = target_date or date.today()
        # Look back up to 7 days before target date so historical & weekend dates fetch NAV active on target_date
        start_date = target - datetime.timedelta(days=7)

        start_str = start_date.strftime("%Y-%m-%d")
        end_str = target.strftime("%Y-%m-%d")

        try:
            c = Crawler()
            data = c.fetch(
                start=start_str, end=end_str, fund_code=fund_code, kind="YAT"
            )
            if data is None or data.empty:
                data = c.fetch(
                    start=start_str, end=end_str, fund_code=fund_code, kind="BYF"
                )
            if data is None or data.empty:
                data = c.fetch(
                    start=start_str, end=end_str, fund_code=fund_code, kind="EMK"
                )

            if data is None or data.empty:
                raise DataFetchError(
                    f"No data found for fund {fund_code} between {start_str} and {end_str}"
                )

            # Since fetch sorts chronologically by date (or we can just take the last element)
            # Actually pytefas fetch returns sorted by date, fund_code.
            # We want the most recent price.
            price = data.iloc[-1]["price"]
            return Decimal(str(price))
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(
                f"Failed to fetch TEFAS data for {fund_code}: {e}"
            ) from e

    def get_fund_history(
        self, fund_code: str, start_date: date, end_date: date
    ) -> list[PricePoint]:
        """Get historical NAV data for a fund, chunked to prevent TEFAS server hangs."""
        if Crawler is None:
            raise DataFetchError("pytefas is not installed")

        import pandas as pd
        from dateutil.relativedelta import relativedelta

        c = Crawler()
        all_data = pd.DataFrame()

        current_start = start_date
        known_kind = None
        consecutive_failures = 0

        try:
            while current_start <= end_date:
                # Chunk in 12 month intervals to prevent TEFAS server hanging but reduce request count
                current_end = min(current_start + relativedelta(months=12), end_date)

                start_str = current_start.strftime("%Y-%m-%d")
                end_str = current_end.strftime("%Y-%m-%d")

                logger.info(
                    f"Fetching TEFAS chunk for {fund_code}: {start_str} to {end_str}"
                )

                data = None
                kinds_to_try = [known_kind] if known_kind else ["YAT", "BYF", "EMK"]

                for k in kinds_to_try:
                    import time

                    original_sleep = time.sleep
                    try:
                        time.sleep = lambda x: original_sleep(0.1)
                        data = c.fetch(
                            start=start_str, end=end_str, fund_code=fund_code, kind=k
                        )
                        if data is not None and not data.empty:
                            known_kind = k
                            break
                    except Exception as fetch_err:
                        import logging

                        logging.getLogger(__name__).warning(
                            f"TEFAS fetch error for {fund_code} ({k}): {fetch_err}"
                        )
                        data = None
                    finally:
                        time.sleep = original_sleep

                if data is not None and not data.empty:
                    all_data = pd.concat([all_data, data])
                    consecutive_failures = 0
                else:
                    consecutive_failures += 1

                if consecutive_failures > 0:
                    logger.warning(
                        f"Aborting TEFAS fetch for {fund_code} due to chunk failure (likely blocked)."
                    )
                    break

                current_start = current_end + relativedelta(days=1)
                time.sleep(0.5)

            if all_data.empty:
                return []

            all_data = all_data.drop_duplicates(subset=["date"]).sort_values("date")

            history = []
            for _, row in all_data.iterrows():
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
            raise DataFetchError(
                f"Failed to fetch TEFAS history for {fund_code}: {e}"
            ) from e

    def get_all_fund_prices(self) -> dict[str, dict[str, typing.Any]]:
        """Fetch ALL TEFAS funds in bulk (concurrent API calls per kind).

        Returns dict of {fund_code: {'price': Decimal, 'name': str, 'kind': str}}
        """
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
            """Fetch a single TEFAS kind and return list of (code, info) tuples."""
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
        """Fetch fund valör (buy/sell settlement days T+X) from TEFAS FonAnaliz detail page.

        Returns:
            {'buy_valor_days': int, 'sell_valor_days': int}
        """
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

                # Look through table rows or list items for Alış Valörü and Satış Valörü
                for tag in soup.find_all(["li", "tr", "td", "span", "div"]):
                    txt = tag.get_text(" ", strip=True)
                    if "Alış Valörü" in txt:
                        match = re.search(r"Alış Valörü\s*[:\s]*(\d+)", txt)
                        if match:
                            buy_val = int(match.group(1))
                    elif "Satış Valörü" in txt:
                        match = re.search(r"Satış Valörü\s*[:\s]*(\d+)", txt)
                        if match:
                            sell_val = int(match.group(1))

                return {"buy_valor_days": buy_val, "sell_valor_days": sell_val}
        except Exception as e:
            logger.warning(f"Could not dynamically fetch valör for {fund_code}: {e}")
            return default_result
