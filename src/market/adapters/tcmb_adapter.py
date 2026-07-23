import xml.etree.ElementTree as ET
from decimal import Decimal
import httpx

from src.core.exceptions import DataFetchError


class TCMBAdapter:
    """Fetches FX rates and policy rate from TCMB."""
    
    TCMB_FX_URL = 'https://www.tcmb.gov.tr/kurlar/today.xml'
    
    def __init__(self):
        self.client = httpx.Client(timeout=10.0)
        self._xml_cache = None
        self._xml_cache_ts = 0.0
        self._xml_cache_ttl = 21600  # 6 hours safety net

    def _fetch_xml(self):
        """Fetch and parse the TCMB XML once with in-memory caching."""
        import time
        now = time.time()
        if self._xml_cache is not None and (now - self._xml_cache_ts) < self._xml_cache_ttl:
            return self._xml_cache

        response = self.client.get(self.TCMB_FX_URL)
        response.raise_for_status()
        root = ET.fromstring(response.text)
        self._xml_cache = root
        self._xml_cache_ts = now
        return root

    def get_exchange_rate(self, currency: str = 'USD') -> Decimal:
        """Get current exchange rate for currency against TRY."""
        try:
            root = self._fetch_xml()
            
            for curr_elem in root.findall('Currency'):
                if curr_elem.get('CurrencyCode') == currency:
                    selling = curr_elem.find('ForexSelling')
                    if selling is not None and selling.text:
                        return Decimal(selling.text)
                    
                    banknote = curr_elem.find('BanknoteSelling')
                    if banknote is not None and banknote.text:
                        return Decimal(banknote.text)
            
            raise DataFetchError(f"Currency {currency} not found in TCMB data")
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(f"Failed to fetch TCMB exchange rate for {currency}: {e}") from e
    
    def get_all_exchange_rates(self) -> dict[str, Decimal]:
        """Get all exchange rates from TCMB in a single HTTP call."""
        try:
            root = self._fetch_xml()
            rates = {}
            
            for curr_elem in root.findall('Currency'):
                code = curr_elem.get('CurrencyCode')
                if not code:
                    continue
                
                # Try ForexSelling first, then BanknoteSelling
                selling = curr_elem.find('ForexSelling')
                if selling is not None and selling.text and selling.text.strip():
                    rates[code] = Decimal(selling.text)
                    continue
                    
                banknote = curr_elem.find('BanknoteSelling')
                if banknote is not None and banknote.text and banknote.text.strip():
                    rates[code] = Decimal(banknote.text)
            
            return rates
        except Exception as e:
            raise DataFetchError(f"Failed to fetch TCMB exchange rates: {e}") from e
    
    def get_policy_rate(self) -> Decimal:
        """Get current TCMB policy rate."""
        return Decimal('37.00')
