from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src.core.config import SyncConfig
from src.core.models import AssetType, Holding
from src.sync.coordinator import SyncCoordinator
from src.sync.models import ParsedHolding, ParsedPortfolio


@pytest.fixture
def mock_deps():
    config = SyncConfig(
        imap_host="imap.test.com", imap_username="user@test.com", auto_apply_trades=True
    )
    storage = MagicMock()
    tracker = MagicMock()
    storage.get_cash_balance.return_value = Decimal("0")
    storage.get_holdings.return_value = []
    storage.get_trades.return_value = []
    storage.get_pending_trades.return_value = []
    return config, storage, tracker


@pytest.fixture
def coordinator(mock_deps):
    config, storage, tracker = mock_deps
    return SyncCoordinator(config, storage, tracker)


def test_run_email_sync_storage_error(coordinator, mock_deps):
    _, storage, _ = mock_deps
    storage.get_holdings.side_effect = Exception("DB Connection Lost")

    with patch.object(coordinator.parser, "fetch_unread_attachments", return_value=[]):
        res = coordinator.run_email_sync()
        assert res.status == "error"
        assert any("DB Connection Lost" in e for e in res.errors)


def test_run_email_sync_attachment_parse_error(coordinator):
    attachments = [("corrupted.xml", b"bad xml"), ("statement.pdf", b"pdf content")]
    with (
        patch.object(
            coordinator.parser, "fetch_unread_attachments", return_value=attachments
        ),
        patch.object(
            coordinator.parser,
            "parse_xml_trade_confirmation",
            side_effect=Exception("XML Error"),
        ),
        patch.object(coordinator.parser, "parse_trade_confirmation", return_value=[]),
        patch.object(
            coordinator.parser, "parse_portfolio_statement", return_value=None
        ),
    ):
        res = coordinator.run_email_sync()
        assert res.status in ("error", "partial")
        assert len(res.errors) >= 1
        assert "XML Error" in res.errors[0]


def test_run_browser_sync_failure(coordinator):
    with patch("src.sync.browser_sync.BrowserStatementScraper") as MockScraper:
        mock_instance = MockScraper.return_value
        mock_instance.scrape_portfolio.return_value = None

        res = coordinator.run_browser_sync()
        assert res.status == "error"
        assert "Tarayıcı eşitlemesi başarısız" in res.errors[0]


def test_run_excel_sync_failure(coordinator):
    with patch.object(
        coordinator.excel_parser, "parse_excel_statement", return_value=None
    ):
        res = coordinator.run_excel_sync(b"empty", "bad.xlsx")
        assert res.status == "error"
        assert "Dosya okunamadı" in res.errors[0]


def test_run_text_sync_failure(coordinator):
    with patch.object(
        coordinator.text_parser, "parse_text_statement", return_value=None
    ):
        res = coordinator.run_text_sync("invalid text")
        assert res.status == "error"
        assert "Yapıştırılan metinde geçerli fon" in res.errors[0]


def test_reconcile_and_apply_partial_errors(coordinator, mock_deps):
    _, storage, tracker = mock_deps

    storage.set_cash_balance.side_effect = Exception("Cash Lock Error")
    tracker.sync_holding.side_effect = Exception("Holding Lock Error")

    holding = ParsedHolding(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        quantity=Decimal("100"),
        cost_basis=Decimal("10"),
        current_nav=Decimal("12"),
    )
    parsed = ParsedPortfolio(
        statement_date=datetime.now(),
        cash_balance=Decimal("5000.00"),
        holdings=[holding],
    )

    res = coordinator._reconcile_and_apply(
        parsed, source="excel", started_at=datetime.now()
    )
    assert res.status == "partial"
    assert len(res.errors) == 1
    assert "Cash Lock Error" in res.errors[0]

    storage.save_sync_log.assert_called_once()
    saved_log = storage.save_sync_log.call_args[0][0]
    assert saved_log.status == "partial"


def test_reconcile_and_apply_delete_closed_holding_error(coordinator, mock_deps):
    _, storage, _ = mock_deps
    local_tie = Holding(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        quantity=Decimal("10"),
        cost_basis=Decimal("100"),
        purchase_date=datetime.now(),
    )
    local_gld = Holding(
        asset_code="GLD",
        asset_type=AssetType.GOLD,
        quantity=Decimal("50"),
        cost_basis=Decimal("1000"),
        purchase_date=datetime.now(),
    )
    storage.get_holdings.return_value = [local_tie, local_gld]
    storage.get_holding.side_effect = lambda code: (
        local_tie if code == "TIE" else local_gld
    )
    storage.delete_holding.side_effect = Exception("Delete DB Error")

    parsed_gld = ParsedHolding(
        asset_code="GLD",
        asset_type=AssetType.GOLD,
        quantity=Decimal("50"),
        cost_basis=Decimal("1000"),
        current_nav=Decimal("1200"),
    )
    parsed = ParsedPortfolio(
        statement_date=datetime.now(), cash_balance=Decimal("0"), holdings=[parsed_gld]
    )

    res = coordinator._reconcile_and_apply(
        parsed, source="browser", started_at=datetime.now()
    )
    assert res.status == "success"
