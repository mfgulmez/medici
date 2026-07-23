from decimal import Decimal

from src.core.exceptions import DataFetchError
from src.market.adapters.tcmb_adapter import TCMBAdapter


class GoldAdapter:
    """Fetches gram gold price in TRY."""
    
    def __init__(self, tcmb_adapter: TCMBAdapter):
        self.tcmb_adapter = tcmb_adapter
    
    def get_gold_price(self) -> Decimal:
        """Get current gram gold price in TRY."""
        try:
            usd_try = self.tcmb_adapter.get_exchange_rate('USD')
            
            # Fetch live ounce price from Yahoo Finance
            import urllib.request
            import json
            
            req = urllib.request.Request(
                'https://query1.finance.yahoo.com/v8/finance/chart/GC=F', 
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            try:
                res = urllib.request.urlopen(req, timeout=5)
                data = json.loads(res.read())
                ons_usd = Decimal(str(data['chart']['result'][0]['meta']['regularMarketPrice']))
            except Exception:
                # Fallback to an approximate current value if network fails
                ons_usd = Decimal('4077.00')
            
            # 1 troy ounce = 31.1035 grams
            gram_gold_tl = (ons_usd / Decimal('31.1035')) * usd_try
            
            # Add a typical bank spread (e.g., 5%) to better match IsCep selling price
            # Or just return raw spot price. We return raw spot price so it matches market baseline.
            return gram_gold_tl.quantize(Decimal('0.01'))
        except Exception as e:
            raise DataFetchError(f"Failed to calculate gold price: {e}") from e
