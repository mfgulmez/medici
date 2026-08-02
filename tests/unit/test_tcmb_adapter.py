import pytest
from unittest.mock import patch, MagicMock
from decimal import Decimal
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.core.exceptions import DataFetchError

def test_get_exchange_rate_today_success():
    adapter = TCMBAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = """<?xml version="1.0" encoding="UTF-8"?>
    <Tarih_Date Tarih="23.07.2026">
        <Currency CurrencyCode="USD">
            <ForexBuying>35.1234</ForexBuying>
            <ForexSelling>35.1500</ForexSelling>
        </Currency>
    </Tarih_Date>
    """
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        rate = adapter.get_exchange_rate('USD')
        assert rate == Decimal('35.1500')

def test_get_exchange_rate_historical_success():
    adapter = TCMBAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = """<?xml version="1.0" encoding="UTF-8"?>
    <Tarih_Date Tarih="01.01.2026">
        <Currency CurrencyCode="EUR">
            <ForexBuying>40.1234</ForexBuying>
            <ForexSelling>40.1500</ForexSelling>
        </Currency>
    </Tarih_Date>
    """
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        rate = adapter.get_exchange_rate('EUR')
        assert rate == Decimal('40.1500')

def test_get_exchange_rate_failure():
    adapter = TCMBAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 404 # Data not found for weekend maybe
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        with pytest.raises(DataFetchError):
            adapter.get_exchange_rate('USD')
