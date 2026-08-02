import pytest
from unittest.mock import patch, MagicMock
from decimal import Decimal
from src.market.adapters.gold_adapter import GoldAdapter
from src.core.exceptions import DataFetchError

def test_get_gold_price_success():
    mock_tcmb = MagicMock()
    mock_tcmb.get_exchange_rate.return_value = Decimal('35.00')
    
    adapter = GoldAdapter(mock_tcmb)
    
    mock_response = MagicMock()
    mock_response.read.return_value = b'{"chart": {"result": [{"meta": {"regularMarketPrice": 2000.0}}]}}'
    
    with patch('urllib.request.urlopen', return_value=mock_response):
        price = adapter.get_gold_price()
        assert abs(price - Decimal('2250.55')) <= Decimal('0.01')

def test_get_gold_price_fallback():
    mock_tcmb = MagicMock()
    mock_tcmb.get_exchange_rate.return_value = Decimal('35.00')
    
    adapter = GoldAdapter(mock_tcmb)
    
    with patch('urllib.request.urlopen', side_effect=Exception("Network error")):
        price = adapter.get_gold_price()
        assert price > Decimal('0')
