from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src.core.exceptions import DataFetchError
from src.market.adapters.gold_adapter import GoldAdapter


def test_get_gold_price_success():
    mock_tcmb = MagicMock()
    mock_tcmb.get_exchange_rate.return_value = Decimal("35.00")

    adapter = GoldAdapter(mock_tcmb)

    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "chart": {"result": [{"meta": {"regularMarketPrice": 2000.0}}]}
    }
    mock_resp.status_code = 200

    mock_client = MagicMock()
    mock_client.get.return_value = mock_resp
    mock_client.__enter__.return_value = mock_client

    with patch("httpx.Client", return_value=mock_client):
        price = adapter.get_gold_price()
        assert abs(price - Decimal("2250.55")) <= Decimal("0.01")


def test_get_gold_price_raises_data_fetch_error():
    mock_tcmb = MagicMock()
    mock_tcmb.get_exchange_rate.return_value = Decimal("35.00")

    adapter = GoldAdapter(mock_tcmb)

    mock_client = MagicMock()
    mock_client.get.side_effect = Exception("Network error")
    mock_client.__enter__.return_value = mock_client

    with patch("httpx.Client", return_value=mock_client):
        with pytest.raises(DataFetchError):
            adapter.get_gold_price()
