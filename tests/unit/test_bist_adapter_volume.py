from datetime import date
from unittest.mock import MagicMock

from src.market.adapters.bist_adapter import BISTAdapter


def test_bist_adapter_extracts_volume():
    adapter = BISTAdapter()
    mock_client = MagicMock()

    # Sample Yahoo Finance v8 JSON response with volume
    fake_response = {
        "chart": {
            "result": [
                {
                    "timestamp": [1767225600, 1767312000],  # 2026-01-01, 2026-01-02
                    "indicators": {
                        "quote": [
                            {
                                "close": [10.5, 11.0],
                                "high": [10.8, 11.2],
                                "low": [10.2, 10.9],
                                "volume": [1500000, 2200000],
                            }
                        ],
                        "adjclose": [{"adjclose": [10.5, 11.0]}],
                    },
                }
            ]
        }
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = fake_response
    mock_client.get.return_value = mock_resp
    adapter.client = mock_client

    points = adapter.get_stock_history("THYAO", date(2026, 1, 1), date(2026, 1, 2))

    assert len(points) == 2
    assert points[0].volume == 1500000
    assert points[1].volume == 2200000


def test_bist_adapter_handles_missing_volume():
    adapter = BISTAdapter()
    mock_client = MagicMock()

    # Response with null / missing volume entries
    fake_response = {
        "chart": {
            "result": [
                {
                    "timestamp": [1767225600],
                    "indicators": {
                        "quote": [
                            {
                                "close": [10.5],
                                "high": [10.8],
                                "low": [10.2],
                                "volume": [None],
                            }
                        ],
                        "adjclose": [{"adjclose": [10.5]}],
                    },
                }
            ]
        }
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = fake_response
    mock_client.get.return_value = mock_resp
    adapter.client = mock_client

    points = adapter.get_stock_history("THYAO", date(2026, 1, 1), date(2026, 1, 1))

    assert len(points) == 1
    assert points[0].volume is None
