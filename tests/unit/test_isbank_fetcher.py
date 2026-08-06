import pytest
from unittest.mock import patch, MagicMock
import pandas as pd
from datetime import datetime
from src.market.isbank_fetcher import ISBankFetcher


@pytest.fixture
def fetcher():
    return ISBankFetcher()


@patch("isyatirimhisse.fetch_stock_data")
def test_get_stock_data_success_and_cache(mock_fetch_data, fetcher):
    df_mock = pd.DataFrame(
        {"Close": [100.0, 102.5]}, index=pd.date_range("2026-01-01", periods=2)
    )
    mock_fetch_data.return_value = df_mock

    # First call - should fetch from mock
    res1 = fetcher.get_stock_data("THYAO.IS")
    assert res1 is not None
    assert not res1.empty
    assert mock_fetch_data.call_count == 1

    # Second call - should hit cache
    res2 = fetcher.get_stock_data("THYAO.IS")
    assert res2 is not None
    assert mock_fetch_data.call_count == 1  # call count did not increase
    assert res1.equals(res2)


@patch("isyatirimhisse.fetch_stock_data")
def test_get_stock_data_custom_start_date(mock_fetch_data, fetcher):
    df_mock = pd.DataFrame({"Close": [50.0]})
    mock_fetch_data.return_value = df_mock

    res = fetcher.get_stock_data("GARAN", start_date="01-06-2026")
    assert res is not None
    mock_fetch_data.assert_called_once_with(symbols="GARAN", start_date="01-06-2026")


@patch("isyatirimhisse.fetch_stock_data")
def test_get_stock_data_empty_or_invalid(mock_fetch_data, fetcher):
    # Test empty DataFrame
    mock_fetch_data.return_value = pd.DataFrame()
    assert fetcher.get_stock_data("AKBNK") is None

    # Test non-DataFrame return
    mock_fetch_data.return_value = "Not A DataFrame"
    assert fetcher.get_stock_data("YKBNK", start_date="01-01-2026") is None


@patch("isyatirimhisse.fetch_stock_data")
def test_get_stock_data_exception(mock_fetch_data, fetcher):
    mock_fetch_data.side_effect = Exception("Network Connection Error")
    res = fetcher.get_stock_data("SAHOL")
    assert res is None


@patch("isyatirimhisse.fetch_financials")
def test_get_financial_ratios_success_and_cache(mock_fetch_fin, fetcher):
    df_mock = pd.DataFrame(
        {"F/K": [5.2, 6.1], "PD/DD": [1.1, 1.5]}, index=["THYAO", "GARAN"]
    )
    mock_fetch_fin.return_value = df_mock

    res1 = fetcher.get_financial_ratios(["THYAO.IS", "GARAN"])
    assert res1 is not None
    assert mock_fetch_fin.call_count == 1
    mock_fetch_fin.assert_called_once_with(symbols=["THYAO", "GARAN"])

    # Test cache hit with different ordering / symbol case
    res2 = fetcher.get_financial_ratios(["garan", "thyao.is"])
    assert res2 is not None
    assert mock_fetch_fin.call_count == 1
    assert res1.equals(res2)


@patch("isyatirimhisse.fetch_financials")
def test_get_financial_ratios_empty_and_exception(mock_fetch_fin, fetcher):
    # Empty DataFrame
    mock_fetch_fin.return_value = pd.DataFrame()
    assert fetcher.get_financial_ratios(["BIMAS"]) is None

    # Exception
    mock_fetch_fin.side_effect = Exception("API Timeout")
    assert fetcher.get_financial_ratios(["ASELS"]) is None
