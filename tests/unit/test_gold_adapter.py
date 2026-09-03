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


def test_get_gold_history_success():
    mock_tcmb = MagicMock()
    adapter = GoldAdapter(mock_tcmb)

    from datetime import date

    ts1 = 1767225600  # 2026-01-01

    gold_json = {
        "chart": {
            "result": [
                {
                    "timestamp": [ts1],
                    "indicators": {
                        "adjclose": [{"adjclose": [2000.0]}],
                        "quote": [{"close": [2000.0]}],
                    },
                }
            ]
        }
    }

    usd_json = {
        "chart": {
            "result": [
                {
                    "timestamp": [ts1],
                    "indicators": {
                        "adjclose": [{"adjclose": [35.0]}],
                        "quote": [{"close": [35.0]}],
                    },
                }
            ]
        }
    }

    def mock_get(url, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "GC=F" in url:
            mock_resp.json.return_value = gold_json
        else:
            mock_resp.json.return_value = usd_json
        return mock_resp

    mock_client = MagicMock()
    mock_client.get.side_effect = mock_get
    mock_client.__enter__.return_value = mock_client

    with patch("httpx.Client", return_value=mock_client):
        points = adapter.get_gold_history("2026-01-01", "2026-01-02")
        assert len(points) == 1
        assert points[0].date == date(2026, 1, 1)
        assert points[0].price > Decimal("0")


def test_get_gold_history_empty_or_error():
    mock_tcmb = MagicMock()
    adapter = GoldAdapter(mock_tcmb)

    mock_resp = MagicMock()
    mock_resp.status_code = 500

    mock_client = MagicMock()
    mock_client.get.return_value = mock_resp
    mock_client.__enter__.return_value = mock_client

    with patch("httpx.Client", return_value=mock_client):
        points = adapter.get_gold_history("2026-01-01", "2026-01-02")
        assert points == []


def test_get_gold_history_forward_fills_us_holiday():
    """Verify that when US market is closed (no GC=F data), gold price forward-fills from prior close x live USDTRY."""
    from datetime import date

    mock_tcmb = MagicMock()
    adapter = GoldAdapter(mock_tcmb)

    ts_day1 = 1672358400  # 2022-12-30 (Friday)
    ts_day2 = (
        1672617600  # 2023-01-02 (Monday - US Holiday, COMEX closed, Turkish banks open)
    )

    # GC=F only has day 1
    gold_json = {
        "chart": {
            "result": [
                {
                    "timestamp": [ts_day1],
                    "indicators": {
                        "adjclose": [{"adjclose": [1820.0]}],
                        "quote": [{"close": [1820.0]}],
                    },
                }
            ]
        }
    }

    # USDTRY has both day 1 and day 2
    usd_json = {
        "chart": {
            "result": [
                {
                    "timestamp": [ts_day1, ts_day2],
                    "indicators": {
                        "adjclose": [{"adjclose": [18.70, 18.75]}],
                        "quote": [{"close": [18.70, 18.75]}],
                    },
                }
            ]
        }
    }

    def mock_get(url, **kwargs):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        if "GC=F" in url:
            mock_resp.json.return_value = gold_json
        else:
            mock_resp.json.return_value = usd_json
        return mock_resp

    mock_client = MagicMock()
    mock_client.get.side_effect = mock_get
    mock_client.__enter__.return_value = mock_client

    with patch("httpx.Client", return_value=mock_client):
        points = adapter.get_gold_history("2022-12-30", "2023-01-02")
        # Should contain both days
        assert len(points) == 2
        p1 = points[0]
        p2 = points[1]
        assert p1.date == date(2022, 12, 30)
        assert p2.date == date(2023, 1, 2)
        # Expected day 2 price = (1820 / 31.1035) * 18.75 = ~1097.14 TL (> 1000 TL, not sub-lira!)
        assert p2.price > Decimal("1000.0")
        expected_day2 = (
            (Decimal("1820.0") / Decimal("31.1035")) * Decimal("18.75")
        ).quantize(Decimal("0.0001"))
        assert p2.price == expected_day2
