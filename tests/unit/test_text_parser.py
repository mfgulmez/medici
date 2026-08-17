from decimal import Decimal

from src.sync.text_parser import TextStatementParser


def test_text_parser_init():
    parser = TextStatementParser()
    assert parser is not None


def test_parse_turkish_number():
    parser = TextStatementParser()
    val = parser._parse_turkish_number("1.234,56")
    assert val == Decimal("1234.56")


def test_parse_quantity():
    parser = TextStatementParser()
    val = parser._parse_quantity("1.234")
    assert val == Decimal("1.234")


def test_parse_text_statement_empty():
    parser = TextStatementParser()
    portfolio = parser.parse_text_statement("No relevant data here")
    assert len(portfolio.holdings) == 0


def test_deduce_asset_type():
    from src.core.models import AssetType

    parser = TextStatementParser()
    assert parser._deduce_asset_type("TI2") == AssetType.TEFAS_FUND
    assert parser._deduce_asset_type("ISCTR") == AssetType.EQUITY
    assert parser._deduce_asset_type("USD") == AssetType.CURRENCY
