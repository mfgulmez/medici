from decimal import Decimal

from src.core.utils import normalize_rate, parse_turkish_number


def test_parse_turkish_number():
    assert parse_turkish_number("5.000,00") == Decimal("5000.00")
    assert parse_turkish_number("1.234,56") == Decimal("1234.56")
    assert parse_turkish_number("1000") == Decimal("1000")
    assert parse_turkish_number("1.000") == Decimal("1000")
    assert parse_turkish_number("10,50") == Decimal("10.50")
    assert parse_turkish_number("1.234.567,89") == Decimal("1234567.89")
    assert parse_turkish_number("100.5") == Decimal("100.5")
    assert parse_turkish_number("-50,25") == Decimal("-50.25")
    assert parse_turkish_number("invalid") == Decimal("0")


def test_normalize_rate():
    assert normalize_rate(15.5) == Decimal("0.155")
    assert normalize_rate("15.5") == Decimal("0.155")
    assert normalize_rate(Decimal("10.2")) == Decimal("0.102")


def test_sanitize_csv_cell():
    from src.core.utils import sanitize_csv_cell

    assert sanitize_csv_cell("=1+1") == "'=1+1"
    assert sanitize_csv_cell("+cmd|' /C calc'!A0") == "'+cmd|' /C calc'!A0"
    assert sanitize_csv_cell("-5+5") == "'-5+5"
    assert sanitize_csv_cell("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert sanitize_csv_cell("\tTAB_INJECT") == "'\tTAB_INJECT"
    assert sanitize_csv_cell("Normal Trade Note") == "Normal Trade Note"
    assert sanitize_csv_cell(1234.56) == 1234.56

