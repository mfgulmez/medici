import logging
import time
from datetime import date
from decimal import Decimal
from typing import Optional

from src.core.models import PricePoint
from src.core.exceptions import DataFetchError

logger = logging.getLogger(__name__)

try:
    from pytefas import Crawler
except ImportError:
    Crawler = None


class TEFASAdapter:
    """Fetches mutual fund NAV data from TEFAS."""
    
    def __init__(self):
        if Crawler is None:
            logger.warning("pytefas is not installed. TEFASAdapter will fail on fetch.")

    def get_fund_price(self, fund_code: str, target_date: Optional[date] = None) -> Decimal:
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
            data = c.fetch(start=start_str, end=end_str, fund_code=fund_code)
            
            if data is None or data.empty:
                raise DataFetchError(f"No data found for fund {fund_code} between {start_str} and {end_str}")
            
            # Since fetch sorts chronologically by date (or we can just take the last element)
            # Actually pytefas fetch returns sorted by date, fund_code. 
            # We want the most recent price.
            price = data.iloc[-1]['price']
            return Decimal(str(price))
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(f"Failed to fetch TEFAS data for {fund_code}: {e}") from e
    
    def get_fund_history(self, fund_code: str, start_date: date, end_date: date) -> list[PricePoint]:
        """Get historical NAV data for a fund."""
        if Crawler is None:
            raise DataFetchError("pytefas is not installed")
            
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")
        
        try:
            c = Crawler()
            time.sleep(10)  # Rate limit handling (6 req/min = 1 req/10s)
            data = c.fetch(start=start_str, end=end_str, fund_code=fund_code)
            
            if data is None or data.empty:
                return []
                
            history = []
            for _, row in data.iterrows():
                row_date = row['date']
                if hasattr(row_date, 'date'):
                    d = row_date.date()
                elif isinstance(row_date, str):
                    d = date.fromisoformat(row_date)
                else:
                    d = row_date
                
                history.append(PricePoint(
                    date=d,
                    price=Decimal(str(row['price']))
                ))
            return history
        except Exception as e:
            raise DataFetchError(f"Failed to fetch TEFAS history for {fund_code}: {e}") from e

    def get_all_fund_prices(self) -> dict[str, dict]:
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
        
        def _fetch_kind(kind: str) -> list[tuple[str, dict]]:
            """Fetch a single TEFAS kind and return list of (code, info) tuples."""
            results = []
            try:
                c = Crawler()
                data = c.fetch(start=start_str, end=end_str, kind=kind)
                if data is None or data.empty:
                    return results
                
                if 'date' in data.columns:
                    latest_date = data['date'].max()
                    data = data[data['date'] == latest_date]
                
                for _, row in data.iterrows():
                    code = row.get('fund_code', '')
                    if not code:
                        continue
                    results.append((code, {
                        'price': Decimal(str(row.get('price', 0))),
                        'name': row.get('fund_name', ''),
                        'kind': kind,
                    }))
            except Exception as e:
                logger.error(f"Error fetching TEFAS bulk data for kind={kind}: {e}")
            return results
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {executor.submit(_fetch_kind, kind): kind for kind in ['YAT', 'EMK', 'BYF']}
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
        except ImportError:
            BeautifulSoup = None

        default_result = {'buy_valor_days': 1, 'sell_valor_days': 2}
        if len(fund_code) != 3:
            return default_result
        if BeautifulSoup is None:
            return default_result

        url = f"https://www.tefas.gov.tr/tr/fon-detayli-analiz/{fund_code.upper()}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        try:
            with httpx.Client(timeout=10.0, headers=headers) as client:
                resp = client.get(url, follow_redirects=True)
                if resp.status_code != 200:
                    return default_result

                soup = BeautifulSoup(resp.text, 'html.parser')
                buy_val = 1
                sell_val = 2

                # Look through table rows or list items for Alış Valörü and Satış Valörü
                for tag in soup.find_all(['li', 'tr', 'td', 'span', 'div']):
                    txt = tag.get_text(" ", strip=True)
                    if "Alış Valörü" in txt:
                        match = re.search(r'Alış Valörü\s*[:\s]*(\d+)', txt)
                        if match:
                            buy_val = int(match.group(1))
                    elif "Satış Valörü" in txt:
                        match = re.search(r'Satış Valörü\s*[:\s]*(\d+)', txt)
                        if match:
                            sell_val = int(match.group(1))

                return {'buy_valor_days': buy_val, 'sell_valor_days': sell_val}
        except Exception as e:
            logger.warning(f"Could not dynamically fetch valör for {fund_code}: {e}")
            return default_result

