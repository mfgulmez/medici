from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src.core.exceptions import DataFetchError
from src.market.adapters.tcmb_adapter import TCMBAdapter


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

    with patch.object(adapter.client, "get", return_value=mock_response):
        rate = adapter.get_exchange_rate("USD")
        assert rate == Decimal("35.1500")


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

    with patch.object(adapter.client, "get", return_value=mock_response):
        rate = adapter.get_exchange_rate("EUR")
        assert rate == Decimal("40.1500")


def test_get_exchange_rate_failure():
    adapter = TCMBAdapter()

    mock_response = MagicMock()
    mock_response.status_code = 404  # Data not found for weekend maybe

    with patch.object(adapter.client, "get", return_value=mock_response):
        with pytest.raises(DataFetchError):
            adapter.get_exchange_rate("USD")


def test_get_exchange_rate_history():
    from datetime import date
    from decimal import Decimal
    from unittest.mock import MagicMock, patch

    from src.market.adapters.tcmb_adapter import TCMBAdapter

    adapter = TCMBAdapter()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "chart": {
            "result": [
                {
                    "timestamp": [1704067200],
                    "indicators": {"adjclose": [{"adjclose": [30.5]}]},
                }
            ]
        }
    }
    with patch.object(adapter.client, "get", return_value=mock_response):
        history = adapter.get_exchange_rate_history(
            "USD", date(2024, 1, 1), date(2024, 1, 2)
        )
        assert len(history) > 0
        assert history[0].price == Decimal("30.5")


def test_get_exchange_rate_history_fail():
    from datetime import date
    from unittest.mock import MagicMock, patch

    from src.market.adapters.tcmb_adapter import TCMBAdapter

    adapter = TCMBAdapter()
    mock_response = MagicMock()
    mock_response.status_code = 404

    with patch.object(adapter.client, "get", return_value=mock_response):
        history = adapter.get_exchange_rate_history(
            "USD", date(2024, 1, 1), date(2024, 1, 2)
        )
        assert len(history) == 0


def test_get_exchange_rate_history_eur():
    from datetime import date
    from decimal import Decimal
    from unittest.mock import MagicMock, patch

    from src.market.adapters.tcmb_adapter import TCMBAdapter

    adapter = TCMBAdapter()
    mock_usd = MagicMock()
    mock_usd.status_code = 200
    mock_usd.json.return_value = {
        "chart": {
            "result": [
                {
                    "timestamp": [1704067200],
                    "indicators": {"adjclose": [{"adjclose": [30.5]}]},
                }
            ]
        }
    }
    mock_eur = MagicMock()
    mock_eur.status_code = 200
    mock_eur.json.return_value = {
        "chart": {
            "result": [
                {
                    "timestamp": [1704067200],
                    "indicators": {"adjclose": [{"adjclose": [1.1]}]},
                }
            ]
        }
    }
    with patch.object(adapter.client, "get", side_effect=[mock_eur, mock_usd]):
        history = adapter.get_exchange_rate_history(
            "EUR", date(2024, 1, 1), date(2024, 1, 2)
        )
        assert len(history) > 0
        assert history[0].price == Decimal("1.1")
