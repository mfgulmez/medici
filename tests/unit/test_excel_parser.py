import pytest
from decimal import Decimal
from src.sync.excel_parser import ExcelStatementParser
from src.core.models import AssetType

def test_excel_parser_asset_deduction():
    parser = ExcelStatementParser()
    assert parser._deduce_asset_type("TIV") == AssetType.MONEY_MARKET
    assert parser._deduce_asset_type("AFA") == AssetType.FOREIGN_EQUITY
    assert parser._deduce_asset_type("GLD") == AssetType.GOLD
    assert parser._deduce_asset_type("IPV") == AssetType.FIXED_INCOME
    assert parser._deduce_asset_type("IPO") == AssetType.IPO
    assert parser._deduce_asset_type("THYAO") == AssetType.EQUITY

def test_excel_parser_turkish_numbers():
    parser = ExcelStatementParser()
    assert parser._parse_turkish_number("1.234,56") == Decimal("1234.56")
    assert parser._parse_turkish_number("100,00") == Decimal("100.00")
    assert parser._parse_turkish_number(None) == Decimal("0")
    assert parser._parse_turkish_number("invalid") == Decimal("0")

def test_excel_parser_csv_fallback_and_parsing():
    parser = ExcelStatementParser()
    csv_content = (
        "Kurum,Bakiye Turu,Tutar,Fiyat\n"
        "Banka,Vadesiz Nakit Bakiye,1500.00,\n"
        "THYAO,100,250.00,280.00\n"
        "TIV,500,10.00,11.00\n"
    ).encode('iso-8859-9')
    
    res = parser.parse_excel_statement(csv_content, "statement.csv")
    assert res is not None
    assert res.cash_balance == Decimal("1500.00")
    assert len(res.holdings) == 2
    assert res.holdings[0].asset_code == "THYAO"
    assert res.holdings[0].quantity == Decimal("100")

def test_excel_parser_invalid_file():
    parser = ExcelStatementParser()
    res = parser.parse_excel_statement(b"invalid binary data", "corrupt.xlsx")
    assert res is None
