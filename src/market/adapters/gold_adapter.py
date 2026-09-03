import typing
from decimal import Decimal

from src.core.exceptions import DataFetchError
from src.core.resilience import CircuitBreaker
from src.market.adapters.tcmb_adapter import TCMBAdapter


class GoldAdapter:
    """Fetches gram gold price in TRY."""

    def __init__(self, tcmb_adapter: TCMBAdapter):
        self.tcmb_adapter = tcmb_adapter
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5, recovery_timeout=60.0
        )

    def get_gold_price(self) -> Decimal:
        """Get current gram gold price in TRY."""
        try:
            usd_try = self.tcmb_adapter.get_exchange_rate("USD")

            import httpx

            url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F"
            with self.circuit_breaker.guard():
                with httpx.Client(
                    timeout=10.0, headers={"User-Agent": "Mozilla/5.0"}
                ) as client:
                    resp = client.get(url)
                    resp.raise_for_status()
                    data = resp.json()
                    ons_usd = Decimal(
                        str(data["chart"]["result"][0]["meta"]["regularMarketPrice"])
                    )

            # 1 troy ounce = 31.1035 grams
            gram_gold_tl = (ons_usd / Decimal("31.1035")) * usd_try
            return gram_gold_tl.quantize(Decimal("0.01"))
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(f"Failed to calculate gold price: {e}") from e

    def get_gold_history(
        self, start_date: typing.Any, end_date: typing.Any
    ) -> list[typing.Any]:
        """Fetch historical Gram Gold price in TRY using direct Yahoo v8 chart API."""
        import logging
        from datetime import date as dt_date
        from datetime import datetime

        import httpx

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

        ts_start = int(
            datetime(start_dt.year, start_dt.month, start_dt.day).timestamp()
        )
        ts_end = (
            int(datetime(end_dt.year, end_dt.month, end_dt.day).timestamp()) + 86400
        )

        headers = {"User-Agent": "Mozilla/5.0"}

        def _fetch_series(symbol: str) -> dict[dt_date, float]:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={ts_start}&period2={ts_end}&interval=1d"
            with httpx.Client(timeout=10.0, headers=headers) as client:
                resp = client.get(url)
                if resp.status_code != 200:
                    return {}
                data = resp.json()
                res_list = data.get("chart", {}).get("result")
                if not res_list:
                    return {}
                res = res_list[0]
                timestamps = res.get("timestamp", [])
                adjclose_list = (
                    res.get("indicators", {})
                    .get("adjclose", [{}])[0]
                    .get("adjclose", [])
                )
                closes = (
                    res.get("indicators", {}).get("quote", [{}])[0].get("close", [])
                )

                series = {}
                for i, ts in enumerate(timestamps):
                    p_val = None
                    if i < len(adjclose_list) and adjclose_list[i] is not None:
                        p_val = adjclose_list[i]
                    elif i < len(closes) and closes[i] is not None:
                        p_val = closes[i]
                    if p_val and p_val > 0:
                        d = datetime.fromtimestamp(ts).date()
                        series[d] = float(p_val)
                return series

        try:
            gold_map = _fetch_series("GC=F")
            usd_map = _fetch_series("USDTRY=X") or _fetch_series("TRY=X")

            if not gold_map or not usd_map:
                return []

            # Component-level forward fill across union of dates to handle US/TR market holiday desynchronization
            all_dates = sorted(set(gold_map.keys()).union(usd_map.keys()))
            points = []
            last_ons: float | None = None
            last_usd: float | None = None

            for d in all_dates:
                if d in gold_map:
                    last_ons = gold_map[d]
                if d in usd_map:
                    last_usd = usd_map[d]

                if (
                    last_ons is not None
                    and last_usd is not None
                    and last_ons > 0
                    and last_usd > 0
                ):
                    gram_gold_tl = (
                        Decimal(str(last_ons)) / Decimal("31.1035")
                    ) * Decimal(str(last_usd))
                    price = gram_gold_tl.quantize(Decimal("0.0001"))
                    points.append(
                        PricePoint(date=d, price=price, high=price, low=price)
                    )

            return points
        except Exception as e:
            logging.getLogger(__name__).error(
                f"[GoldAdapter] Failed to fetch historical gold data: {e}"
            )
            return []
