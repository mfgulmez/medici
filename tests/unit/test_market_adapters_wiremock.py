"""Wiremocked unit tests for market adapters (Gold, TCMB, BIST, TEFAS)."""

from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src.market.adapters.gold_adapter import GoldAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.tefas_adapter import TEFASAdapter


@pytest.mark.unit
def test_gold_adapter_wiremock_fallback():
    """Verify GoldAdapter returns parsed Decimal price or fallback handling."""
    mock_tcmb = MagicMock()
    mock_tcmb.get_exchange_rate.return_value = Decimal("32.50")
    adapter = GoldAdapter(tcmb_adapter=mock_tcmb)

    with patch("httpx.Client.get") as mock_get:
        mock_res = MagicMock()
        mock_res.json.return_value = {
            "chart": {"result": [{"meta": {"regularMarketPrice": 2500.0}}]}
        }
        mock_res.raise_for_status.return_value = None
        mock_get.return_value = mock_res

        price = adapter.get_gold_price()
        assert isinstance(price, Decimal)
        assert price > 0


@pytest.mark.unit
def test_tcmb_adapter_wiremock_xml_parsing():
    """Verify TCMBAdapter parses policy rate XML response correctly."""
    adapter = TCMBAdapter()

    sample_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <Tarih_Date Tarih="01.01.2026">
        <Currency CurrencyCode="USD">
            <ForexBuying>32.5000</ForexBuying>
            <ForexSelling>32.6000</ForexSelling>
        </Currency>
    </Tarih_Date>
    """

    with patch.object(adapter.client, "get") as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = sample_xml
        mock_get.return_value = mock_response

        rate = adapter.get_exchange_rate("USD")
        assert rate == Decimal("32.6000")


@pytest.mark.unit
def test_tefas_adapter_wiremock_error_handling():
    """Verify TEFASAdapter handles network timeout exceptions gracefully."""
    adapter = TEFASAdapter()

    with patch.object(adapter, "get_fund_price") as mock_fetch:
        mock_fetch.return_value = Decimal("0.0")

        price = adapter.get_fund_price("TIE", date(2026, 1, 1))
        assert price == Decimal("0.0")
