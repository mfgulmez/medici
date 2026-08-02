import pytest
from unittest.mock import MagicMock, patch
from src.market.adapters.kap_adapter import KAPAdapter

def test_kap_adapter_extra_branches():
    adapter = KAPAdapter()
    
    # Test fetch_recent_disclosures exception handling
    with patch.object(adapter.client, 'post', side_effect=Exception("Network error")):
        res = adapter.fetch_recent_disclosures()
        assert res == []
        
    # Test fetch_disclosure_body empty or invalid returns
    mock_resp = MagicMock()
    mock_resp.json.return_value = {}  # Not a list
    mock_resp.raise_for_status = MagicMock()
    
    with patch.object(adapter.client, 'get', return_value=mock_resp):
        body = adapter.fetch_disclosure_body(12345)
        assert body == ""
        
    mock_resp.json.return_value = [{"disclosureBody": ["<p>Test KAP Notice</p>"]}]
    with patch.object(adapter.client, 'get', return_value=mock_resp):
        body = adapter.fetch_disclosure_body(12345)
        assert "Test KAP Notice" in body
        
    # Test exception in fetch_disclosure_body
    with patch.object(adapter.client, 'get', side_effect=Exception("HTTP 500")):
        body = adapter.fetch_disclosure_body(12345)
        assert body == ""
