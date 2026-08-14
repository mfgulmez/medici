from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src.core.exceptions import DataFetchError
from src.market.adapters.tefas_adapter import TEFASAdapter


def test_get_fund_price_success():
    adapter = TEFASAdapter()

    import pandas as pd

    mock_crawler = MagicMock()
    mock_crawler.fetch.return_value = pd.DataFrame(
        [{"date": "2026-01-15", "price": 12.34}]
    )

    with patch("src.market.adapters.tefas_adapter.Crawler", return_value=mock_crawler):
        price = adapter.get_fund_price("TIE", target_date=date(2026, 1, 15))
        assert price == Decimal("12.34")


def test_get_fund_price_failure():
    adapter = TEFASAdapter()

    import pandas as pd

    mock_crawler = MagicMock()
    mock_crawler.fetch.return_value = pd.DataFrame()

    with patch("src.market.adapters.tefas_adapter.Crawler", return_value=mock_crawler):
        with pytest.raises(DataFetchError):
            adapter.get_fund_price("TIE")


def test_get_fund_history():
    adapter = TEFASAdapter()

    import pandas as pd

    mock_crawler = MagicMock()
    mock_crawler.fetch.return_value = pd.DataFrame(
        [{"date": "2026-01-15", "price": 12.34}, {"date": "2026-01-16", "price": 12.50}]
    )

    with patch("src.market.adapters.tefas_adapter.Crawler", return_value=mock_crawler):
        history = adapter.get_fund_history(
            "TIE", start_date=date(2026, 1, 15), end_date=date(2026, 1, 16), kind="YAT"
        )
        assert len(history) == 2
        assert history[0].price == Decimal("12.34")
        assert history[1].price == Decimal("12.50")


def test_get_fund_history_probe_fail_fast():
    adapter = TEFASAdapter()

    import pandas as pd

    mock_crawler = MagicMock()
    mock_crawler.fetch.return_value = pd.DataFrame()

    with patch("src.market.adapters.tefas_adapter.Crawler", return_value=mock_crawler):
        history = adapter.get_fund_history(
            "INVALID", start_date=date(2026, 1, 15), end_date=date(2026, 1, 16)
        )
        assert history == []



def test_get_all_fund_prices():
    adapter = TEFASAdapter()
    import pandas as pd

    mock_crawler = MagicMock()
    mock_crawler.fetch.return_value = pd.DataFrame(
        [
            {
                "date": "2026-01-15",
                "fund_code": "TIE",
                "price": 12.34,
                "fund_name": "Test Fund",
            }
        ]
    )
    with patch("src.market.adapters.tefas_adapter.Crawler", return_value=mock_crawler):
        res = adapter.get_all_fund_prices()
        assert "TIE" in res
        assert res["TIE"]["price"] == Decimal("12.34")


def test_get_fund_valor():
    adapter = TEFASAdapter()
    assert adapter.get_fund_valor("INVALID") == {
        "buy_valor_days": 1,
        "sell_valor_days": 2,
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = (
        "<html><body><li>Alış Valörü: 2</li><li>Satış Valörü: 3</li></body></html>"
    )

    with patch("httpx.Client") as mock_client:
        mock_client_inst = mock_client.return_value.__enter__.return_value
        mock_client_inst.get.return_value = mock_resp
        val = adapter.get_fund_valor("TIE")
        assert val == {"buy_valor_days": 2, "sell_valor_days": 3}
