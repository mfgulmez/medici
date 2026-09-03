from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.models import SubscriptionStatus, User, UserTier
from src.dashboard.api import router
from src.dashboard.deps import get_backtest_service, get_storage, get_sync_coordinator
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def test_setup(tmp_path):
    db_file = str(tmp_path / "matrix_test.db")
    storage = SQLiteAdapter(db_file)

    mock_bt = MagicMock()
    mock_bt.run_backtest.return_value = {"status": "success"}
    mock_bt.run_optimization.return_value = {"status": "success"}

    mock_sync = MagicMock()
    mock_sync.run_email_sync.return_value = MagicMock(
        status="success", report=None, errors=[], pending_trades_created=0, summary=""
    )
    mock_sync.run_browser_sync.return_value = MagicMock(
        status="success",
        errors=[],
        pending_trades_created=0,
        timestamp=MagicMock(isoformat=lambda: "2026-08-18T00:00:00Z"),
    )

    app = FastAPI()
    app.state.storage = storage
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_backtest_service] = lambda: mock_bt
    app.dependency_overrides[get_sync_coordinator] = lambda: mock_sync

    client = TestClient(app)
    return client, storage, app


def test_free_user_strict_feature_gating(test_setup):
    client, storage, app = test_setup

    free_user = User(
        id="usr_free_strict",
        email="free@strict.com",
        password_hash="pw",
        name="Free Strict",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.EXPIRED,
    )
    storage.create_user(free_user)

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = free_user
        return await call_next(request)

    # 1. Walk-Forward blocked on Free tier
    res_wf = client.post(
        "/api/v1/backtest/run",
        json={
            "start_date": "2024-01-01",
            "end_date": "2024-06-01",
            "funds_to_trade": ["TI2"],
            "run_walk_forward": True,
        },
    )
    assert res_wf.status_code == 403
    assert res_wf.json()["detail"]["code"] == "FEATURE_LOCKED"
    assert res_wf.json()["detail"]["feature"] == "walk_forward"

    # 2. Monte Carlo blocked on Free tier
    res_mc = client.post(
        "/api/v1/backtest/run",
        json={
            "start_date": "2024-01-01",
            "end_date": "2024-06-01",
            "funds_to_trade": ["TI2"],
            "run_monte_carlo": True,
        },
    )
    assert res_mc.status_code == 403
    assert res_mc.json()["detail"]["code"] == "FEATURE_LOCKED"
    assert res_mc.json()["detail"]["feature"] == "monte_carlo"

    # 3. IMAP Email Sync blocked on Free tier
    res_imap = client.post("/api/v1/sync/email")
    assert res_imap.status_code == 403
    assert res_imap.json()["detail"]["code"] == "FEATURE_LOCKED"
    assert res_imap.json()["detail"]["feature"] == "imap_sync"

    # 4. Trade CSV export blocked on Free tier
    res_csv = client.post("/api/v1/backtest/export/csv", json={"trades": []})
    assert res_csv.status_code == 403
    assert res_csv.json()["detail"]["code"] == "FEATURE_LOCKED"
    assert res_csv.json()["detail"]["feature"] == "trade_csv_export"


def test_pro_user_allowed_features(test_setup):
    client, storage, app = test_setup

    pro_user = User(
        id="usr_pro_strict",
        email="pro@strict.com",
        password_hash="pw",
        name="Pro Strict",
        tier=UserTier.PRO,
        subscription_status=SubscriptionStatus.ACTIVE,
    )
    storage.create_user(pro_user)

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = pro_user
        return await call_next(request)

    # 1. Walk-Forward allowed
    res_wf = client.post(
        "/api/v1/backtest/run",
        json={
            "start_date": "2024-01-01",
            "end_date": "2024-06-01",
            "funds_to_trade": ["TI2"],
            "run_walk_forward": True,
        },
    )
    assert res_wf.status_code == 200

    # 2. Monte Carlo allowed
    res_mc = client.post(
        "/api/v1/backtest/run",
        json={
            "start_date": "2024-01-01",
            "end_date": "2024-06-01",
            "funds_to_trade": ["TI2"],
            "run_monte_carlo": True,
        },
    )
    assert res_mc.status_code == 200

    # 3. IMAP sync allowed
    res_imap = client.post("/api/v1/sync/email")
    assert res_imap.status_code == 200

    # 4. Trade CSV export allowed
    res_csv = client.post("/api/v1/backtest/export/csv", json={"trades": []})
    assert res_csv.status_code == 200
