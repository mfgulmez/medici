from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.market.adapters.evds_adapter import EVDSAdapter


def test_evds_fetch_policy_rate_history_success():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "items": [
            {"Tarih": "01-01-2023", "TP_KTF17": "9.00"},
            {"Tarih": "01-02-2023", "TP_KTF17": "8.50"},
            {"Tarih": "22-06-2023", "TP_KTF17": "15.00"},
            {"Tarih": "21-03-2024", "TP_KTF17": "50.00"},
        ]
    }
    mock_client.get.return_value = mock_response

    adapter = EVDSAdapter(api_key="test_key", client=mock_client)
    records = adapter.fetch_policy_rate_history(
        start_date=date(2023, 1, 1), end_date=date(2024, 4, 1)
    )

    assert len(records) == 4
    assert records[0]["date"] == "2023-01-01"
    assert records[0]["policy_rate"] == 9.0
    assert records[0]["series_code"] == "TP.KTF17"
    assert records[-1]["date"] == "2024-03-21"
    assert records[-1]["policy_rate"] == 50.0


def test_evds_fetch_policy_rate_history_fallback_to_aofm():
    mock_client = MagicMock()
    mock_resp1 = MagicMock()
    mock_resp1.status_code = 200
    mock_resp1.json.return_value = {"items": []}

    mock_resp2 = MagicMock()
    mock_resp2.status_code = 200
    mock_resp2.json.return_value = {
        "items": [
            {"Tarih": "15-08-2024", "TP_APIFON4": "52.85"}
        ]
    }
    mock_client.get.side_effect = [mock_resp1, mock_resp2]

    adapter = EVDSAdapter(api_key="test_key", client=mock_client)
    records = adapter.fetch_policy_rate_history()

    assert len(records) == 1
    assert records[0]["date"] == "2024-08-15"
    assert records[0]["policy_rate"] == 52.85
    assert records[0]["series_code"] == "TP.APIFON4"


def test_evds_fetch_policy_rate_missing_api_key():
    adapter = EVDSAdapter(api_key="")
    records = adapter.fetch_policy_rate_history()
    assert records == []


def test_evds_fetch_latest_policy_rate():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "items": [
            {"Tarih": "20-08-2024", "TP_KTF17": "50.00"}
        ]
    }
    mock_client.get.return_value = mock_response

    adapter = EVDSAdapter(api_key="test_key", client=mock_client)
    latest = adapter.fetch_latest_policy_rate()
    assert latest == Decimal("50.0")
