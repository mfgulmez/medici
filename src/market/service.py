import typing
from decimal import Decimal

from src.core.ports import (
    EquityDataPort,
    FundDataPort,
    FXDataPort,
    GoldDataPort,
    IPODataPort,
)
from src.market.adapters.bist_adapter import BISTAdapter
from src.market.cache import MarketCache


class MarketDataService:
    """Aggregated market data service.

    Combines TEFAS, TCMB, Gold, and BIST stock data sources into a single interface.
    Implements caching to respect rate limits.
    """

    def __init__(
        self,
        tefas: FundDataPort | typing.Any,
        tcmb: FXDataPort | typing.Any,
        gold: GoldDataPort | typing.Any,
        cache: MarketCache,
        ipo: IPODataPort | typing.Any | None = None,
        bist: EquityDataPort | typing.Any | None = None,
        tracked_funds: list[str] | None = None,
        storage: typing.Any | None = None,
    ):
        self.tefas = tefas
        self.tcmb = tcmb
        self.gold = gold
        self.cache = cache
        self.ipo = ipo
        self.bist = bist or BISTAdapter()
        self.tracked_funds = tracked_funds or []
        self.storage = storage

    def get_stock_details(self, symbol: str) -> dict[str, typing.Any]:
        """Get full details for a BIST stock."""
        if self.bist and hasattr(self.bist, "get_stock_details"):
            return typing.cast(
                dict[str, typing.Any], self.bist.get_stock_details(symbol)
            )
        return {}

    def get_all_prices(self) -> dict[str, Decimal]:
        """Get current prices for all tracked assets."""
        prices = {}
        for code in self.tracked_funds:
            prices[code] = self.get_fund_price(code)

        try:
            prices["USD"] = self.get_exchange_rate("USD")
        except Exception:
            prices["USD"] = Decimal("0")

        try:
            prices["GOLD"] = self.get_gold_price()
        except Exception:
            prices["GOLD"] = Decimal("0")

        return prices

    def get_fund_price(self, fund_code: str, date: typing.Any = None) -> Decimal:
        """Get fund price with caching and bulk fallback."""
        cache_key = f"fund_{fund_code}_{date or 'latest'}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return Decimal(str(cached))

        # Check bulk fund cache first (0ms lookup if bulk data is cached)
        if date is None:
            bulk_funds = self.cache.get("tefas_all_funds")
            if bulk_funds and fund_code in bulk_funds:
                p_val = Decimal(
                    str(typing.cast(typing.Any, bulk_funds)[fund_code]["price"])
                )
                if p_val > 0:
                    self.cache.set(cache_key, p_val)
                    return p_val

        try:
            if len(fund_code) == 3:
                price = self.tefas.get_fund_price(fund_code, date)
                if price > 0:
                    self.cache.set(cache_key, price)
                    return price
        except Exception as _e:
            pass

        if self.ipo:
            try:
                ipo_price = self.ipo.get_ipo_price(fund_code)
                if ipo_price > 0:
                    val = Decimal(str(ipo_price))
                    self.cache.set(cache_key, val)
                    return val
            except Exception as _e:
                pass

        # Fallback to persistent storage if available
        if self.storage and hasattr(self.storage, "get_latest_price"):
            try:
                stored_price = self.storage.get_latest_price(fund_code)
                if stored_price and stored_price > 0:
                    return Decimal(str(stored_price))
            except Exception as _e:
                pass

        return Decimal("0")

    def get_stock_price(self, symbol: str) -> Decimal:
        """Get BIST stock / IPO live trading price."""
        if not symbol:
            return Decimal("0")
        sym = symbol.strip().upper().replace(".IS", "")
        if (
            sym in ("GLD", "USD", "EUR", "TRY", "GOLD", "CASH", "DEPOSIT")
            or len(sym) < 3
        ):
            return Decimal("0")

        cache_key = f"stock_{sym}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return Decimal(str(cached))
        if self.bist:
            price = self.bist.get_stock_price(sym)
            if price > 0:
                self.cache.set(cache_key, price, ttl=300)
                return price
        return Decimal("0")

    def get_fund_history(
        self,
        fund_code: str,
        start_date: typing.Any,
        end_date: typing.Any,
        kind: str | None = None,
    ) -> list[typing.Any]:
        if len(fund_code) != 3:
            return []
        if hasattr(self.tefas, "get_fund_history"):
            import inspect

            sig = inspect.signature(self.tefas.get_fund_history)
            if "kind" in sig.parameters:
                return typing.cast(
                    list[typing.Any],
                    typing.cast(typing.Any, self.tefas).get_fund_history(
                        fund_code, start_date, end_date, kind=kind
                    ),
                )
            return self.tefas.get_fund_history(fund_code, start_date, end_date)
        return []

    def get_exchange_rate(self, currency: str) -> Decimal:
        cache_key = f"fx_{currency}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return Decimal(str(cached))
        rate = self.tcmb.get_exchange_rate(currency)
        self.cache.set(cache_key, rate, ttl=86400)
        return rate

    def get_gold_price(self) -> Decimal:
        cache_key = "gold_price"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return Decimal(str(cached))
        price = self.gold.get_gold_price()
        self.cache.set(cache_key, price, ttl=7200)
        return price

    def get_policy_rate(self) -> Decimal:
        cache_key = "policy_rate"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return Decimal(str(cached))
        rate = self.tcmb.get_policy_rate()
        self.cache.set(cache_key, rate, ttl=86400)
        return rate

    def get_active_ipos(self) -> list[dict[typing.Any, typing.Any]]:
        if not self.ipo:
            return []
        cache_key = "active_ipos"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return typing.cast(list[dict[typing.Any, typing.Any]], cached)
        ipos = self.ipo.get_active_ipos()
        self.cache.set(cache_key, ipos, ttl=21600)
        return ipos

    def get_ipo_price(self, asset_code: str) -> Decimal:
        """Get current/offering price for an IPO asset."""
        if not self.ipo or not hasattr(self.ipo, "get_ipo_price"):
            return Decimal("0")
        cache_key = f"ipo_price_{asset_code}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return Decimal(str(cached))
        price = self.ipo.get_ipo_price(asset_code)
        if price > 0:
            self.cache.set(cache_key, price, ttl=3600)
        return price

    def warm_up_cache(self) -> None:
        """Pre-populate cache with all critical data on application startup."""
        import logging
        from concurrent.futures import ThreadPoolExecutor, as_completed

        logger = logging.getLogger(__name__)

        # Run independent fetches concurrently: TCMB rates + TEFAS bulk funds
        def _fetch_tcmb() -> tuple[str, int]:
            rates = self.tcmb.get_all_exchange_rates()
            self.cache.set("tcmb_all_rates", rates, ttl=86400)
            for code, rate in rates.items():
                self.cache.set(f"fx_{code}", rate, ttl=86400)
            return ("tcmb", len(rates))

        def _fetch_tefas() -> tuple[str, int]:
            funds = self.tefas.get_all_fund_prices()
            self.cache.set("tefas_all_funds", funds, ttl=900)
            # Also seed individual fund caches for get_fund_price() fast path
            for code, info in funds.items():
                info_dict = typing.cast(dict[str, typing.Any], info)
                if info_dict.get("price") and info_dict["price"] > 0:
                    self.cache.set(f"fund_{code}_latest", info_dict["price"])

            return ("tefas", len(funds))

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(_fetch_tcmb), executor.submit(_fetch_tefas)]
            for future in as_completed(futures):
                try:
                    res = future.result()
                    if res is not None:
                        source, count = res
                    else:
                        continue
                    if source == "tcmb":
                        logger.info(f"TCMB: {count} exchange rates cached.")
                    else:
                        logger.info(f"TEFAS: {count} fund prices cached.")
                except Exception as e:
                    logger.warning(f"Warm-up failed: {e}")

        # 2. Gold price (uses TCMB XML already in adapter cache)
        try:
            gold = self.get_gold_price()
            logger.info(f"Gold: {gold} TL/gram cached.")
        except Exception as e:
            logger.warning(f"Gold warm-up failed: {e}")

        # 3. Active IPOs
        try:
            ipos = self.get_active_ipos()
            logger.info(f"IPO: {len(ipos)} active/draft IPOs cached.")
        except Exception as e:
            logger.warning(f"IPO warm-up failed: {e}")

        # 4. Policy rate
        try:
            rate = self.get_policy_rate()
            logger.info(f"Policy rate: {rate}% cached.")
        except Exception as e:
            logger.warning(f"Policy rate warm-up failed: {e}")

        # 5. BIST Stock & Index Warm-up
        try:
            xu100 = self.get_stock_price("XU100")
            logger.info(f"BIST 100 Index: {xu100} cached.")
        except Exception as e:
            logger.warning(f"BIST warm-up failed: {e}")

    def get_market_summary(self) -> dict[typing.Any, typing.Any]:
        """Get a full market summary: FX, Gold, BİST 100 Index, BİST Stocks, fund prices, policy rate."""
        summary = {
            "USD/TRY": self.get_exchange_rate("USD"),
            "Gold (Gram/TRY)": self.get_gold_price(),
            "BIST 100 (XU100)": self.get_stock_price("XU100"),
            "policy_rate": self.get_policy_rate(),
        }

        for code in self.tracked_funds:
            if len(code) == 3:
                summary[code] = self.get_fund_price(code)
            else:
                summary[code] = self.get_stock_price(code)

        return summary

    def get_full_market_data(self) -> dict[typing.Any, typing.Any]:
        """Get ALL available market data: TCMB currencies, TEFAS funds, IPOs, BIST data.

        Returns {
            'policy_rate': Decimal,
            'gold': Decimal,
            'currencies': {code: rate, ...},
            'funds': {code: {price, name, kind}, ...},
            'ipos': [...],
            'bist': {code: {price, name}, ...}
        }
        """
        import logging

        logger = logging.getLogger(__name__)

        result = {
            "policy_rate": self.get_policy_rate(),
            "gold": self.get_gold_price(),
            "currencies": {},
            "funds": {},
            "ipos": self.get_active_ipos(),
            "bist": {},
        }

        # TCMB: all currencies (single HTTP call)
        cache_key = "tcmb_all_rates"
        cached = self.cache.get(cache_key)
        if cached is not None:
            result["currencies"] = cached
        else:
            try:
                rates = self.tcmb.get_all_exchange_rates()
                self.cache.set(cache_key, rates, ttl=3600)
                result["currencies"] = rates
            except Exception as e:
                logger.error(f"Error fetching TCMB rates: {e}")

        # TEFAS: all funds (bulk, 1 call per kind)
        cache_key = "tefas_all_funds"
        cached = self.cache.get(cache_key)
        if cached is not None:
            result["funds"] = cached
        else:
            try:
                funds = self.tefas.get_all_fund_prices()
                self.cache.set(cache_key, funds, ttl=900)
                result["funds"] = funds
            except Exception as e:
                logger.error(f"Error fetching TEFAS bulk data: {e}")

        # BIST: Index & Stocks
        cache_key = "bist_overview"
        cached = self.cache.get(cache_key)
        if cached is not None and isinstance(cached, dict) and len(cached) > 0:
            result["bist"] = cached
        else:
            try:
                default_stocks = {
                    "XU100": "BİST 100 Endeksi",
                    "METEN": "Meten Portföy / Halka Arz",
                    "THYAO": "Türk Hava Yolları",
                    "GARAN": "Garanti BBVA",
                    "AKBNK": "Akbank",
                    "TUPRS": "Tüpraş",
                    "EREGL": "Ereğli Demir Çelik",
                    "ASELS": "Aselsan",
                    "ISCTR": "İş Bankası (C)",
                    "YKBNK": "Yapı Kredi Bankası",
                }

                bist_data = {}

                # 1. Warm up bulk cache if not done
                if self.bist:
                    if hasattr(self.bist, "_refresh_bulk_data"):
                        self.bist._refresh_bulk_data()
                    self.bist.get_stock_price("XU100")

                    # Add all actively trading BIST stocks from the bulk cache
                    if hasattr(self.bist, "_price_cache"):
                        for sym, (price, _ts) in self.bist._price_cache.items():
                            bist_data[sym] = {
                                "name": default_stocks.get(sym, sym),
                                "price": str(price),
                            }

                # 2. Add XU100 specifically
                if self.bist:
                    xu100_price = self.bist.get_stock_price("XU100")
                    bist_data["XU100"] = {
                        "name": "BİST 100 Endeksi",
                        "price": str(xu100_price) if xu100_price > 0 else "0.00",
                    }

                self.cache.set(cache_key, bist_data, ttl=300)
                result["bist"] = bist_data
            except Exception as e:
                logger.error(f"Error fetching BIST market data: {e}")

        return result
