from decimal import Decimal
from typing import Optional

from src.market.adapters.tefas_adapter import TEFASAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.gold_adapter import GoldAdapter
from src.market.adapters.ipo_adapter import IPOAdapter
from src.market.cache import MarketCache


class MarketDataService:
    """Aggregated market data service.
    
    Combines TEFAS, TCMB, and gold data sources into a single interface.
    Implements caching to respect rate limits.
    """
    
    def __init__(
        self, 
        tefas: TEFASAdapter, 
        tcmb: TCMBAdapter, 
        gold: GoldAdapter, 
        cache: MarketCache,
        ipo: Optional[IPOAdapter] = None,
        tracked_funds: Optional[list[str]] = None
    ):
        self.tefas = tefas
        self.tcmb = tcmb
        self.gold = gold
        self.cache = cache
        self.ipo = ipo
        self.tracked_funds = tracked_funds or []
    
    def get_all_prices(self) -> dict[str, Decimal]:
        """Get current prices for all tracked assets."""
        prices = {}
        for code in self.tracked_funds:
            prices[code] = self.get_fund_price(code)
            
        prices['USD'] = self.get_usd_rate()
        prices['GOLD'] = self.get_gold_price()
        
        return prices
    
    def get_fund_price(self, fund_code: str, date=None) -> Decimal:
        """Get fund price with caching and bulk fallback."""
        cache_key = f"fund_{fund_code}_{date or 'latest'}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
            
        # Check bulk fund cache first (0ms lookup if bulk data is cached)
        if date is None:
            bulk_funds = self.cache.get('tefas_all_funds')
            if bulk_funds and fund_code in bulk_funds:
                p_val = Decimal(str(bulk_funds[fund_code]['price']))
                if p_val > 0:
                    self.cache.set(cache_key, p_val)
                    return p_val
                    
        try:
            if len(fund_code) == 3:
                price = self.tefas.get_fund_price(fund_code, date)
                if price > 0:
                    self.cache.set(cache_key, price)
                    return price
            else:
                raise ValueError("Not a 3-character TEFAS fund code.")
        except Exception as e:
            if self.ipo:
                try:
                    ipo_price = self.ipo.get_ipo_price(fund_code)
                    if ipo_price > 0:
                        val = Decimal(str(ipo_price))
                        self.cache.set(cache_key, val)
                        return val
                except Exception:
                    pass
            import logging
            logging.getLogger(__name__).error(f"Error fetching fund {fund_code}: {e}")
            
        return Decimal('0')

        
    def get_fund_history(self, fund_code: str, start_date, end_date):
        if len(fund_code) != 3:
            return []
        return self.tefas.get_fund_history(fund_code, start_date, end_date)

    def get_exchange_rate(self, currency: str) -> Decimal:
        cache_key = f"fx_{currency}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        rate = self.tcmb.get_exchange_rate(currency)
        self.cache.set(cache_key, rate, ttl=86400)
        return rate
        
    def get_gold_price(self) -> Decimal:
        cache_key = "gold_price"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        price = self.gold.get_gold_price()
        self.cache.set(cache_key, price, ttl=7200)
        return price

    def get_policy_rate(self) -> Decimal:
        cache_key = "policy_rate"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        rate = self.tcmb.get_policy_rate()
        self.cache.set(cache_key, rate, ttl=86400)
        return rate

    def get_active_ipos(self) -> list[dict]:
        if not self.ipo:
            return []
        cache_key = "active_ipos"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        ipos = self.ipo.get_active_ipos()
        self.cache.set(cache_key, ipos, ttl=21600)
        return ipos

    def warm_up_cache(self):
        """Pre-populate cache with all critical data on application startup."""
        import logging
        logger = logging.getLogger(__name__)

        # 1. TCMB: All exchange rates (single XML fetch)
        try:
            rates = self.tcmb.get_all_exchange_rates()
            self.cache.set('tcmb_all_rates', rates, ttl=86400)
            for code, rate in rates.items():
                self.cache.set(f'fx_{code}', rate, ttl=86400)
            logger.info(f"TCMB: {len(rates)} exchange rates cached.")
        except Exception as e:
            logger.warning(f"TCMB warm-up failed: {e}")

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

    def get_market_summary(self) -> dict:
        """Get a full market summary: FX, gold, fund prices, policy rate."""
        summary = {
            'USD/TRY': self.get_exchange_rate('USD'),
            'Gold (Gram/TRY)': self.get_gold_price(),
            'policy_rate': self.get_policy_rate()
        }
        
        for code in self.tracked_funds:
            summary[code] = self.get_fund_price(code)
            
        return summary

    def get_full_market_data(self) -> dict:
        """Get ALL available market data: all TCMB currencies + all TEFAS funds.
        
        Returns {
            'policy_rate': Decimal,
            'gold': Decimal,
            'currencies': {code: rate, ...},
            'funds': {code: {price, name, kind}, ...}
        }
        """
        import logging
        logger = logging.getLogger(__name__)
        
        result = {
            'policy_rate': self.get_policy_rate(),
            'gold': self.get_gold_price(),
            'currencies': {},
            'funds': {},
            'ipos': self.get_active_ipos(),
        }
        
        # TCMB: all currencies (single HTTP call)
        cache_key = 'tcmb_all_rates'
        cached = self.cache.get(cache_key)
        if cached is not None:
            result['currencies'] = cached
        else:
            try:
                rates = self.tcmb.get_all_exchange_rates()
                self.cache.set(cache_key, rates, ttl=3600)
                result['currencies'] = rates
            except Exception as e:
                logger.error(f"Error fetching TCMB rates: {e}")
        
        # TEFAS: all funds (bulk, 1 call per kind)
        cache_key = 'tefas_all_funds'
        cached = self.cache.get(cache_key)
        if cached is not None:
            result['funds'] = cached
        else:
            try:
                funds = self.tefas.get_all_fund_prices()
                self.cache.set(cache_key, funds, ttl=900)
                result['funds'] = funds
            except Exception as e:
                logger.error(f"Error fetching TEFAS bulk data: {e}")
        
        return result


