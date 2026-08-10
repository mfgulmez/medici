import logging
import typing
from datetime import date, datetime

from src.core.ports import MarketDataPort

logger = logging.getLogger(__name__)


class MarketQueryService:
    def __init__(self, market_port: MarketDataPort):
        self.market_port = market_port

    def get_historical_price(self, asset_code: str, target_date: date) -> str:
        """Fetch historical price for a specific asset on a specific date."""
        # Check Gold
        if asset_code == "GLD":
            try:
                price = self.market_port.gold.get_gold_price()
                return str(price)
            except Exception:
                pass

        # Check TEFAS first
        try:
            if len(asset_code) == 3:
                price = self.market_port.tefas.get_fund_price(asset_code, target_date)
                if price > 0:
                    return str(price)
        except Exception:
            pass

        # Fallback to general market service get_fund_price (looks back 7 days)
        try:
            price = self.market_port.get_fund_price(asset_code)
            if price > 0:
                return str(price)
        except Exception:
            pass

        # Check TCMB
        try:
            rate = self.market_port.get_exchange_rate(asset_code)
            if rate > 0:
                return str(rate)
        except Exception:
            pass

        # Check IPOs
        if self.market_port.ipo:
            try:
                price = self.market_port.ipo.get_ipo_price(asset_code)
                if price > 0:
                    return str(price)
            except Exception:
                pass

        # Check BIST via Yahoo Finance API
        if asset_code not in (
            "GLD",
            "GOLD",
            "ALTIN",
            "XAU",
            "GA1",
            "GRAM_GOLD",
            "USD",
            "EUR",
            "TRY",
        ):
            try:
                import httpx

                dt_start = datetime(
                    target_date.year, target_date.month, target_date.day
                )
                ts_start = int(dt_start.timestamp())
                ts_end = ts_start + 86400 * 5  # fetch 5 days ahead

                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{asset_code}.IS?period1={ts_start}&period2={ts_end}&interval=1d"
                with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}) as client:
                    resp = client.get(url, timeout=5.0)
                    if resp.status_code == 200:
                        data = resp.json()
                        result = data.get("chart", {}).get("result")
                        if result:
                            adjclose = (
                                result[0]
                                .get("indicators", {})
                                .get("adjclose", [{}])[0]
                                .get("adjclose")
                            )
                            if (
                                adjclose
                                and len(adjclose) > 0
                                and adjclose[0] is not None
                            ):
                                return str(round(adjclose[0], 2))
            except Exception as e:
                logger.warning(
                    f"Failed to fetch BIST history via Yahoo for {asset_code}: {e}"
                )

        return "0"

    def get_historical_price_range(
        self, asset_code: str, start_date: date, end_date: date
    ) -> list[dict[typing.Any, typing.Any]]:
        """Fetch historical price range for a specific asset."""
        from datetime import timedelta

        # TIME TRAVEL HACK: Map simulated 2026+ dates back to 2024 for real API data
        shift_years = 0
        if start_date.year > 2024:
            shift_years = start_date.year - 2024
            real_start = start_date - timedelta(days=365 * shift_years)
            real_end = end_date - timedelta(days=365 * shift_years)
        else:
            real_start = start_date
            real_end = end_date

        history_points = []

        # Check Database price_snapshots table first
        storage = getattr(self.market_port, "storage", None)
        if storage and hasattr(storage, "get_price_history"):
            try:
                snapshots = storage.get_price_history(asset_code, start_date, end_date)
                if snapshots:
                    for s in snapshots:
                        history_points.append(
                            {
                                "date": s.timestamp.date().isoformat(),
                                "price": str(s.price),
                            }
                        )
                    if history_points:
                        return history_points
            except Exception as e:
                logger.warning(
                    f"Failed to fetch database price history for {asset_code}: {e}"
                )

        # Check TEFAS first
        try:
            if len(asset_code) == 3:
                points = self.market_port.tefas.get_fund_history(
                    asset_code, real_start, real_end
                )
                if points:
                    for p in points:
                        sim_date = p.date + timedelta(days=365 * shift_years)
                        history_points.append(
                            {"date": sim_date.isoformat(), "price": str(p.price)}
                        )
                    return history_points
        except Exception as e:
            logger.warning(f"Failed to fetch TEFAS history range for {asset_code}: {e}")


        # Check BIST via Yahoo Finance API
        if asset_code not in (
            "GLD",
            "GOLD",
            "ALTIN",
            "XAU",
            "GA1",
            "GRAM_GOLD",
            "USD",
            "EUR",
            "TRY",
        ):
            date_ranges_to_try = [(real_start, real_end, shift_years)]
            if shift_years > 0:
                date_ranges_to_try.append((start_date, end_date, 0))

            for cur_start, cur_end, cur_shift in date_ranges_to_try:
                try:
                    import httpx

                    ts_start = int(
                        datetime(
                            cur_start.year, cur_start.month, cur_start.day
                        ).timestamp()
                    )
                    ts_end = (
                        int(
                            datetime(
                                cur_end.year, cur_end.month, cur_end.day
                            ).timestamp()
                        )
                        + 86400
                    )

                    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{asset_code}.IS?period1={ts_start}&period2={ts_end}&interval=1d"
                    with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}) as client:
                        resp = client.get(url, timeout=5.0)
                        if resp.status_code == 200:
                            data = resp.json()
                            result = data.get("chart", {}).get("result")
                            if result:
                                timestamps = result[0].get("timestamp", [])
                                adjclose = (
                                    result[0]
                                    .get("indicators", {})
                                    .get("adjclose", [{}])[0]
                                    .get("adjclose", [])
                                )

                                for i, ts in enumerate(timestamps):
                                    if i < len(adjclose) and adjclose[i] is not None:
                                        dt = datetime.fromtimestamp(ts).date()
                                        sim_dt = dt + timedelta(days=365 * cur_shift)
                                        history_points.append(
                                            {
                                                "date": sim_dt.isoformat(),
                                                "price": str(round(adjclose[i], 2)),
                                            }
                                        )
                                if history_points:
                                    return history_points
                except Exception as e:
                    logger.warning(
                        f"Failed to fetch BIST history range via Yahoo for {asset_code}: {e}"
                    )


        # Fallback: if no history found from Yahoo (e.g., recent or active IPOs)
        if not history_points:
            base_price = 0.0
            ipo_adapter = getattr(self.market_port, "ipo", None)
            if ipo_adapter:
                try:
                    active_ipos = (
                        self.market_port.get_active_ipos()
                        if hasattr(self.market_port, "get_active_ipos")
                        else []
                    )
                    for ipo_item in active_ipos:
                        code_val = ipo_item.get("asset_code") or ipo_item.get("code")
                        if code_val == asset_code and ipo_item.get("price"):
                            base_price = float(ipo_item["price"])
                            break
                    if base_price == 0.0 and hasattr(ipo_adapter, "get_ipo_price"):
                        base_price = float(ipo_adapter.get_ipo_price(asset_code) or 0.0)
                except Exception:
                    pass


            if base_price > 0:
                curr_dt = start_date
                while curr_dt <= end_date:
                    history_points.append(
                        {
                            "date": curr_dt.isoformat(),
                            "price": str(round(base_price, 2)),
                        }
                    )
                    curr_dt += timedelta(days=1)

        return history_points

