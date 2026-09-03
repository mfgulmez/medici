from datetime import date
from unittest.mock import MagicMock

import pytest

from src.core.exceptions import DataFetchError
from src.market.adapters.evds_adapter import EVDSAdapter


def test_evds_adapter_parses_cpi_and_computes_rates():
    adapter = EVDSAdapter(api_key="test_key")
    mock_client = MagicMock()

    fake_evds_response = {
        "totalCount": 3,
        "items": [
            {"Tarih": "2024-1", "TP_FG_J0": "1850.00"},
            {"Tarih": "2024-2", "TP_FG_J0": "1942.50"},  # +5% MoM
            {"Tarih": "2024-3", "TP_FG_J0": "2039.625"},  # +5% MoM
        ],
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = fake_evds_response
    mock_client.get.return_value = mock_resp
    adapter.client = mock_client

    records = adapter.fetch_cpi_history(date(2024, 1, 1), date(2024, 3, 1))

    assert len(records) == 3
    assert records[0]["year_month"] == "2024-01"
    assert records[0]["cpi_index"] == 1850.00
    assert records[0]["mom_rate"] is None  # First point
    assert records[0]["release_date"] == "2024-02-03"

    assert records[1]["year_month"] == "2024-02"
    assert records[1]["cpi_index"] == 1942.50
    assert records[1]["mom_rate"] == 0.05
    assert records[1]["release_date"] == "2024-03-03"

    assert records[2]["year_month"] == "2024-03"
    assert records[2]["release_date"] == "2024-04-03"


def test_evds_adapter_auth_failure():
    adapter = EVDSAdapter(api_key="invalid_key")
    mock_client = MagicMock()

    mock_resp = MagicMock()
    mock_resp.status_code = 403
    mock_client.get.return_value = mock_resp
    adapter.client = mock_client

    with pytest.raises(DataFetchError, match="authentication failed"):
        adapter.fetch_cpi_history()
