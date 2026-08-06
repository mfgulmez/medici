import pytest
import xml.etree.ElementTree as ET
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch
import pandas as pd

from src.market.adapters.tefas_adapter import TEFASAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.ipo_adapter import IPOAdapter


def test_tefas_adapter_methods():
    adapter = TEFASAdapter()

    mock_crawler_inst = MagicMock()
    df_sample = pd.DataFrame(
        [
            {
                "date": "2026-01-01",
                "price": 15.25,
                "fund_code": "TIE",
                "fund_name": "TIE Fund",
            }
        ]
    )
    mock_crawler_inst.fetch.return_value = df_sample

    with patch(
        "src.market.adapters.tefas_adapter.Crawler", return_value=mock_crawler_inst
    ):
        price = adapter.get_fund_price("TIE")
        assert price == Decimal("15.25")

        hist = adapter.get_fund_history("TIE", date(2026, 1, 1), date(2026, 1, 5))
        assert len(hist) == 1
        assert hist[0].price == Decimal("15.25")

        all_funds = adapter.get_all_fund_prices()
        assert "TIE" in all_funds

    with patch("httpx.Client") as mock_client:
        mock_resp = MagicMock()
        mock_resp.text = "<li>Valör Bilgisi: Alış Valörü: T+1, Satış Valörü: T+2</li>"
        mock_client.return_value.__enter__.return_value.get.return_value = mock_resp

        val = adapter.get_fund_valor("TIE")
        assert isinstance(val, dict)


def test_tcmb_adapter_methods():
    adapter = TCMBAdapter()

    xml_str = """<?xml version="1.0" encoding="UTF-8"?>
    <Tarih_Date>
        <Currency CurrencyCode="USD">
            <ForexSelling>35.50</ForexSelling>
            <BanknoteSelling>35.60</BanknoteSelling>
        </Currency>
        <Currency CurrencyCode="EUR">
            <ForexSelling>38.20</ForexSelling>
        </Currency>
    </Tarih_Date>
    """
    root = ET.fromstring(xml_str)

    with patch.object(adapter, "_fetch_xml", return_value=root):
        usd = adapter.get_exchange_rate("USD")
        assert usd == Decimal("35.50")

        all_rates = adapter.get_all_exchange_rates()
        assert "USD" in all_rates
        assert "EUR" in all_rates
        assert all_rates["EUR"] == Decimal("38.20")


def test_ipo_adapter_methods():
    adapter = IPOAdapter()

    html_sample = """
    <html>
        <body>
            <article class="index-list">
                <div class="il-halka-arz-sirket">Test Şirket A.Ş.</div>
                <div class="il-bist-kod">TEST</div>
                <time>10-11 Ocak</time>
                <div class="il-badge">Yeni! Talep toplanıyor</div>
            </article>
            <article class="index-list">
                <div class="il-halka-arz-sirket">İkinci Şirket</div>
                <div class="il-bist-kod">IKNCI</div>
                <time>15 Ocak</time>
                <div class="il-badge">Başvuru</div>
            </article>
        </body>
    </html>
    """

    with patch.object(adapter, "_fetch_page", return_value=html_sample):
        ipos = adapter.get_active_ipos()
        assert len(ipos) == 2
        assert ipos[0]["asset_code"] == "TEST"
        assert ipos[0]["status"] == "ACTIVE"
        assert ipos[1]["status"] == "DRAFT"
