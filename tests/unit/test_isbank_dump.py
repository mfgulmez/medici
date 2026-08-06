import pytest
from decimal import Decimal
from datetime import datetime
from src.scripts.dump_isbank_dom import parse_turkish_number
from src.sync.models import (
    BankAccountDetail,
    AccountTransaction,
    ParsedPortfolio,
    ReconciliationReport,
)


def test_parse_turkish_number_helper():
    assert parse_turkish_number("1.418,50 TL") == 1418.50
    assert parse_turkish_number("500,00") == 500.00
    assert parse_turkish_number("10.000") == 10000.0
    assert parse_turkish_number("") == 0.0


def test_bank_account_detail_model():
    acc = BankAccountDetail(
        account_no="1234-56789",
        iban="TR120006400000112345678901",
        account_name="Vadesiz TL",
        currency="TRY",
        balance=Decimal("15000.50"),
        available_balance=Decimal("15000.50"),
        account_type="VADESIZ",
    )
    assert acc.account_no == "1234-56789"
    assert acc.balance == Decimal("15000.50")


def test_account_transaction_model():
    tx = AccountTransaction(
        date=datetime(2026, 7, 28),
        description="Gelen FAST Transferi",
        amount=Decimal("2500.00"),
        balance_after=Decimal("17500.50"),
        receipt_no="DEC123456",
        account_no="1234-56789",
        transaction_type="FAST",
    )
    assert tx.amount == Decimal("2500.00")
    assert tx.transaction_type == "FAST"


def test_parsed_portfolio_with_accounts():
    acc = BankAccountDetail(account_no="1234-56789", balance=Decimal("1000.00"))
    tx = AccountTransaction(
        date=datetime.now(), description="Test", amount=Decimal("100.00")
    )

    portfolio = ParsedPortfolio(
        holdings=[],
        cash_balance=Decimal("1000.00"),
        statement_date=datetime.now(),
        bank_accounts=[acc],
        account_transactions=[tx],
    )
    assert len(portfolio.bank_accounts) == 1
    assert len(portfolio.account_transactions) == 1


def test_parse_zero_balance_gold():
    from src.sync.text_parser import TextStatementParser
    from src.core.models import AssetType

    text_parser = TextStatementParser()
    raw_text = """
    Vadesiz Altın
    1270 - TUZLA/İSTANBUL
    TR03 0006 4000 0021 2700 5157 43
    0.00 XAU
    """
    parsed = text_parser.parse_text_statement(raw_text)
    gld_holdings = [h for h in parsed.holdings if h.asset_code == "GLD"]
    assert len(gld_holdings) == 1
    assert gld_holdings[0].quantity == Decimal("0")
    assert gld_holdings[0].asset_type == AssetType.GOLD
