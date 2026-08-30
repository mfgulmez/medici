from decimal import Decimal
from unittest.mock import MagicMock, patch

from src.market.adapters.tcmb_adapter import TCMBAdapter


def test_get_all_exchange_rates():
    adapter = TCMBAdapter()
    mock_xml = """<Tarih_Date>
        <Currency CurrencyCode="USD">
            <ForexSelling>35.50</ForexSelling>
        </Currency>
        <Currency CurrencyCode="EUR">
            <BanknoteSelling>38.20</BanknoteSelling>
        </Currency>
    </Tarih_Date>"""

    mock_resp = MagicMock()
    mock_resp.text = mock_xml
    mock_resp.raise_for_status = MagicMock()

    with patch.object(adapter.client, "get", return_value=mock_resp):
        rates = adapter.get_all_exchange_rates()
        assert "USD" in rates and rates["USD"] == Decimal("35.50")
        assert "EUR" in rates and rates["EUR"] == Decimal("38.20")


def test_get_policy_rate():
    adapter = TCMBAdapter()
    rate = adapter.get_policy_rate()
    assert isinstance(rate, Decimal)
    assert rate > Decimal("0")
