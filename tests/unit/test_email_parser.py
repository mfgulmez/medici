import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal
from src.sync.email_parser import EmailStatementParser
from src.core.models import AssetType, TradeAction


def test_email_statement_parser_init():
    parser = EmailStatementParser("imap.test.com", 993, "user", "pass")
    assert parser.imap_host == "imap.test.com"
    assert parser.username == "user"


@patch("src.sync.email_parser.pdfplumber")
def test_parse_trade_confirmation(mock_pdfplumber):
    mock_pdf = MagicMock()
    mock_page = MagicMock()

    # Mocking a buy trade text inside the PDF
    mock_page.extract_text.return_value = """
    TÜRKİYE İŞ BANKASI A.Ş.
    İŞ PORTFÖY PARA PİYASASI FONU
    TIE
    Alış
    Adet: 15.000,000
    Birim Fiyat: 1,502560
    Tutar: 22.538,40
    Tarih: 23.07.2026
    """
    mock_pdf.pages = [mock_page]
    mock_pdfplumber.open.return_value.__enter__.return_value = mock_pdf

    parser = EmailStatementParser("imap.test.com", 993, "user", "pass")
    trades = parser.parse_trade_confirmation(b"dummy_pdf_content")

    assert isinstance(trades, list)


def test_parse_turkish_number():
    parser = EmailStatementParser("imap.test.com", 993, "user", "pass")
    val = parser._parse_turkish_number("15.000,50")
    assert val == Decimal("15000.50")

    val2 = parser._parse_turkish_number("1,50")
    assert val2 == Decimal("1.50")


def test_determine_trade_action():
    parser = EmailStatementParser("imap.test.com", 993, "user", "pass")
    assert (
        parser._determine_trade_action("Yatırım Fonu Alım Talimatı") == TradeAction.BUY
    )
    assert parser._determine_trade_action("Hisse Senedi Alış") == TradeAction.BUY
    assert (
        parser._determine_trade_action(
            "Fon Satım Dekontu (Satış bedeli hesabınıza alacak kaydedilmiştir)"
        )
        == TradeAction.SELL
    )
    assert (
        parser._determine_trade_action("Virman alacak dekontu - Hisse Satış")
        == TradeAction.SELL
    )
    assert parser._determine_trade_action("Satış") == TradeAction.SELL


def test_parse_xml_sell_trade_confirmation_with_alacak():
    parser = EmailStatementParser("imap.test.com", 993, "user", "pass")
    xml_data = """<CreditNote xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns="urn:oasis:names:specification:ubl:schema:xsd:CreditNote-2">
    <cbc:ID>A022026793319999</cbc:ID>
    <cbc:IssueDate>2026-07-22</cbc:IssueDate>
    <cbc:IssueTime>14:20:00</cbc:IssueTime>
    <cbc:Note>Fon Satım Dekontu - Satış bedeli vadesiz hesabınıza alacak kaydedilmiştir.</cbc:Note>
    <cac:LegalMonetaryTotal>
        <cbc:PayableAmount currencyID="TRY">2000.00</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>
    <cac:CreditNoteLine>
        <cbc:ID>1</cbc:ID>
        <cac:Item>
            <cbc:Description>2,000000</cbc:Description>
            <cbc:Name>Satış Fiyatı</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    <cac:CreditNoteLine>
        <cbc:ID>43</cbc:ID>
        <cac:Item>
            <cbc:Description>809000-TIE</cbc:Description>
            <cbc:Name>Kıymet Kodu-Adı</cbc:Name>
        </cac:Item>
    </cac:CreditNoteLine>
    </CreditNote>"""

    trades = parser.parse_xml_trade_confirmation(xml_data.encode("utf-8"))
    assert len(trades) == 1
    t = trades[0]
    assert t.asset_code == "TIE"
    assert t.action == TradeAction.SELL
    assert t.price == Decimal("2.000000")
    assert t.quantity == Decimal("1000.000000")
