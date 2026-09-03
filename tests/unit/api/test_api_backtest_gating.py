from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.models import SubscriptionStatus, User, UserTier
from src.dashboard.api import router
from src.dashboard.deps import get_backtest_service, get_storage
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def client_and_storage(tmp_path):
    db_file = str(tmp_path / "test_gating.db")
    storage = SQLiteAdapter(db_file)

    mock_bt_service = MagicMock()
    mock_bt_service.run_backtest.return_value = {"status": "success", "result": {}}
    mock_bt_service.run_optimization.return_value = {
        "status": "success",
        "best_params": {},
    }

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_backtest_service] = lambda: mock_bt_service

    client = TestClient(app)
    return client, storage, app


def test_free_user_backtest_daily_quota_limit(client_and_storage):
    client, storage, app = client_and_storage

    # Set state.user to a Free tier user
    free_user = User(
        id="usr_free_gating",
        email="free@quant.com",
        password_hash="x",
        name="Free User",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.EXPIRED,
    )
    storage.create_user(free_user)

    # Middleware sets request.state.user = free_user
    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = free_user
        return await call_next(request)

    req_payload = {
        "start_date": "2024-01-01",
        "end_date": "2024-06-01",
        "initial_capital": 100000,
        "funds_to_trade": ["TI2"],
    }

    # 1. First 5 runs succeed
    for i in range(5):
        res = client.post("/api/v1/backtest/run", json=req_payload)
        assert res.status_code == 200

    # 2. 6th run is rejected with 429 TIER_QUOTA_EXCEEDED
    res_6 = client.post("/api/v1/backtest/run", json=req_payload)
    assert res_6.status_code == 429
    assert res_6.json()["detail"]["code"] == "TIER_QUOTA_EXCEEDED"


def test_free_user_bayesian_optimization_blocked(client_and_storage):
    client, storage, app = client_and_storage

    free_user = User(
        id="usr_free_opt",
        email="free_opt@quant.com",
        password_hash="x",
        name="Free User",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.EXPIRED,
    )
    storage.create_user(free_user)

    @app.middleware("http")
    async def inject_user(request, call_next):
        request.state.user = free_user
        return await call_next(request)

    # Attempt Optuna / Bayesian optimization on Free tier
    opt_payload = {
        "start_date": "2024-01-01",
        "end_date": "2024-06-01",
        "initial_capital": 100000,
        "funds_to_trade": ["TI2"],
        "method": "optuna",
    }

    res = client.post("/api/v1/optimize/run", json=opt_payload)
    assert res.status_code == 403
    assert res.json()["detail"]["code"] == "FEATURE_LOCKED"
