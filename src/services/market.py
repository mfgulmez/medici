import typing
import logging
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
            try:
                import httpx

                ts_start = int(
                    datetime(
                        real_start.year, real_start.month, real_start.day
                    ).timestamp()
                )
                ts_end = (
                    int(
                        datetime(
                            real_end.year, real_end.month, real_end.day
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
                                    sim_dt = dt + timedelta(days=365 * shift_years)
                                    history_points.append(
                                        {
                                            "date": sim_dt.isoformat(),
                                            "price": str(round(adjclose[i], 2)),
                                        }
                                    )
                            return history_points
            except Exception as e:
                logger.warning(
                    f"Failed to fetch BIST history range via Yahoo for {asset_code}: {e}"
                )

        return history_points
