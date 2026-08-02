import logging
from datetime import datetime, date
from src.core.ports import MarketDataPort

logger = logging.getLogger(__name__)

class MarketQueryService:
    def __init__(self, market_port: MarketDataPort):
        self.market_port = market_port

    def get_historical_price(self, asset_code: str, target_date: date) -> str:
        """Fetch historical price for a specific asset on a specific date."""
        # Check Gold
        if asset_code == 'GLD':
            try:
                price = self.market_port.gold.get_gold_price()
                return str(price)
            except:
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
        if len(asset_code) > 3 and asset_code not in ('GLD', 'GOLD', 'ALTIN', 'XAU', 'GA1', 'GRAM_GOLD', 'USD', 'EUR', 'TRY'):
            try:
                import httpx
                
                dt_start = datetime(target_date.year, target_date.month, target_date.day)
                ts_start = int(dt_start.timestamp())
                ts_end = ts_start + 86400 * 5  # fetch 5 days ahead
                
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{asset_code}.IS?period1={ts_start}&period2={ts_end}&interval=1d"
                with httpx.Client(headers={'User-Agent': 'Mozilla/5.0'}) as client:
                    resp = client.get(url, timeout=5.0)
                    if resp.status_code == 200:
                        data = resp.json()
                        result = data.get('chart', {}).get('result')
                        if result:
                            adjclose = result[0].get('indicators', {}).get('adjclose', [{}])[0].get('adjclose')
                            if adjclose and len(adjclose) > 0 and adjclose[0] is not None:
                                return str(round(adjclose[0], 2))
            except Exception as e:
                logger.warning(f"Failed to fetch BIST history via Yahoo for {asset_code}: {e}")
            
        return "0"
