import pytest
from unittest.mock import patch, MagicMock
from src.market.adapters.kap_adapter import KAPAdapter

def test_fetch_recent_disclosures_success():
    adapter = KAPAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"disclosureIndex": 12345, "stockCodes": "TIE", "subject": "Test"}
    ]
    
    with patch.object(adapter.client, 'post', return_value=mock_response):
        disclosures = adapter.fetch_recent_disclosures()
        assert len(disclosures) == 1
        assert disclosures[0]['disclosureIndex'] == 12345

def test_fetch_recent_disclosures_failure():
    adapter = KAPAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.raise_for_status.side_effect = Exception("HTTP Error")
    
    with patch.object(adapter.client, 'post', return_value=mock_response):
        disclosures = adapter.fetch_recent_disclosures()
        assert disclosures == []

def test_fetch_disclosure_body_success():
    adapter = KAPAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {"disclosureBody": ["<html><body><div>Test Body</div></body></html>"]}
    ]
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        body = adapter.fetch_disclosure_body(12345)
        assert body == "Test Body"

def test_fetch_disclosure_body_failure():
    adapter = KAPAdapter()
    
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.raise_for_status.side_effect = Exception("Not found")
    
    with patch.object(adapter.client, 'get', return_value=mock_response):
        body = adapter.fetch_disclosure_body(12345)
        assert body == ""
