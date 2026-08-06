import pytest
from decimal import Decimal
from src.core.utils import parse_turkish_number, normalize_rate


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
