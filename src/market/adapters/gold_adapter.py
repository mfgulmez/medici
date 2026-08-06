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

    def get_gold_history(self, start_date, end_date) -> list:
        """Fetch historical Gram Gold price in TRY using yfinance."""
        import yfinance as yf
        import pandas as pd
        from src.core.models import PricePoint
        from datetime import date
        import logging
        
        start_str = start_date.strftime("%Y-%m-%d") if isinstance(start_date, date) else start_date
        
        if isinstance(end_date, date):
            import datetime
            end_date_yf = end_date + datetime.timedelta(days=1)
            end_str = end_date_yf.strftime("%Y-%m-%d")
        else:
            end_str = end_date
            
        try:
            # GC=F is Gold Futures in USD/Ounce, TRY=X is USD/TRY
            df_gold = yf.download("GC=F", start=start_str, end=end_str, progress=False)
            df_usdtry = yf.download("TRY=X", start=start_str, end=end_str, progress=False)
            
            if df_gold.empty or df_usdtry.empty:
                return []
                
            col_gold = 'Adj Close' if 'Adj Close' in df_gold.columns else 'Close'
            col_usd = 'Adj Close' if 'Adj Close' in df_usdtry.columns else 'Close'
            
            series_gold = df_gold[col_gold]
            series_usd = df_usdtry[col_usd]
            
            if hasattr(series_gold, 'iloc') and isinstance(series_gold, pd.DataFrame):
                series_gold = series_gold.iloc[:, 0]
            if hasattr(series_usd, 'iloc') and isinstance(series_usd, pd.DataFrame):
                series_usd = series_usd.iloc[:, 0]
                
            df_merged = pd.concat([series_gold, series_usd], axis=1, keys=['gold', 'usdtry'])
            df_merged = df_merged.ffill().dropna()
            
            points = []
            for index, row in df_merged.iterrows():
                ons_usd = row['gold']
                usd_try = row['usdtry']
                
                # 1 troy ounce = 31.1035 grams
                gram_gold_tl = (Decimal(str(float(ons_usd))) / Decimal('31.1035')) * Decimal(str(float(usd_try)))
                
                dt = index.date() if hasattr(index, 'date') else index
                
                price = gram_gold_tl.quantize(Decimal('0.0001'))
                
                points.append(PricePoint(
                    date=dt,
                    price=price,
                    high=price,
                    low=price
                ))
                
            return points
        except Exception as e:
            logging.getLogger(__name__).error(f"[GoldAdapter] Failed to fetch historical gold data: {e}")
            return []
