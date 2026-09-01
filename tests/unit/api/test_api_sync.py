from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import patch

from src.core.models import AssetType, TradeAction
from src.sync.models import PendingTrade, SyncLog


def test_sync_endpoints(full_api_client):
    client, mocks = full_api_client
    log = SyncLog(
        id="log1",
        source="email",
        status="success",
        started_at=datetime.now(UTC),
        completed_at=datetime.now(UTC),
        summary="Sync OK",
        error_detail="",
    )
    mocks["storage"].get_sync_logs.return_value = [log]

    pt = PendingTrade(
        id="pt1",
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
        price=Decimal("10.00"),
        date=datetime.now(UTC),
        source="email",
        status="pending",
        created_at=datetime.now(UTC),
    )
    mocks["storage"].get_pending_trades.return_value = [pt]

    res_status = client.get("/api/sync/status")
    assert res_status.status_code == 200
    assert res_status.json()["last_run"]["source"] == "email"
    assert res_status.json()["config"]["imap_password"] == "••••••••"

    res_hist = client.get("/api/sync/history")
    assert res_hist.status_code == 200
    assert len(res_hist.json()) == 1
    assert "started_at" in res_hist.json()[0]
    assert "timestamp" in res_hist.json()[0]
    assert res_hist.json()[0]["started_at"] == res_hist.json()[0]["timestamp"]

    res_pend = client.get("/api/sync/pending")
    assert res_pend.status_code == 200
    assert len(res_pend.json()) == 1

    # Approve pending
    res_app = client.post("/api/sync/pending/pt1/approve")
    assert res_app.status_code == 200
    assert res_app.json()["status"] == "success"
    mocks["tracker"].record_trade.assert_called_once_with(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
        price=Decimal("10.00"),
        notes="Approved sync: email",
        timestamp=pt.date,
        is_sync=True,
    )

    # Reject pending
    res_rej = client.post("/api/sync/pending/pt1/reject")
    assert res_rej.status_code == 200
    assert res_rej.json()["status"] == "success"
    mocks["storage"].update_pending_trade_status.assert_called_with("pt1", "rejected")


def test_sync_config_update(full_api_client):
    client, mocks = full_api_client
    payload = {
        "imap_host": "new.host.com",
        "imap_port": 993,
        "imap_username": "new@test.com",
        "imap_password": "newpassword",
        "auto_apply_trades": True,
        "email_sync_interval_minutes": 30,
    }

    with patch("src.core.config.save_config") as mock_save:
        res = client.post("/api/sync/config", json=payload)
        assert res.status_code == 200
        assert res.json()["status"] == "success"
        assert mocks["config"].sync.imap_host == "new.host.com"
        assert mocks["config"].sync.imap_password == "newpassword"
        mock_save.assert_called_once()


def test_sync_paste_and_browser_endpoints(full_api_client):
    client, _ = full_api_client

    with patch(
        "src.sync.text_parser.TextStatementParser.parse_text_statement"
    ) as mock_parse:
        mock_parse.return_value = None
        res_paste = client.post(
            "/api/sync/paste", json={"raw_text": "BUY 100 TIE at 15.00"}
        )
        assert res_paste.status_code == 200

    with patch(
        "src.sync.browser_sync.BrowserStatementScraper.scrape_portfolio"
    ) as mock_scrape:
        from src.sync.models import ParsedPortfolio

        mock_scrape.return_value = ParsedPortfolio(
            holdings=[],
            cash_balance=Decimal("1000"),
            statement_date=datetime.now(UTC),
        )
        res_brows = client.post("/api/sync/browser")
        assert res_brows.status_code == 200
