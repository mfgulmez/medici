import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.dashboard.deps import get_storage
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def client_and_storage(tmp_path):
    db_file = str(tmp_path / "test_api_sub.db")
    storage = SQLiteAdapter(db_file)

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_storage] = lambda: storage

    client = TestClient(app)
    return client, storage


def test_get_subscription_plans(client_and_storage):
    client, _ = client_and_storage
    response = client.get("/api/v1/subscription/plans")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert len(data["plans"]) == 2
    plan_ids = [p["id"] for p in data["plans"]]
    assert "free" in plan_ids
    assert "pro" in plan_ids


def test_get_subscription_status(client_and_storage):
    client, storage = client_and_storage
    response = client.get("/api/v1/subscription/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "tier" in data
    assert "quotas" in data
    assert "daily_backtests" in data["quotas"]


def test_mock_upgrade_and_cancel(client_and_storage):
    client, storage = client_and_storage

    # 1. Upgrade
    res_up = client.post(
        "/api/v1/subscription/upgrade", json={"plan": "pro", "interval": "monthly"}
    )
    assert res_up.status_code == 200
    assert res_up.json()["tier"] == "pro"

    # 2. Status should reflect Pro
    res_status = client.get("/api/v1/subscription/status")
    assert res_status.json()["tier"] == "pro"

    # 3. Cancel
    res_cancel = client.post("/api/v1/subscription/cancel")
    assert res_cancel.status_code == 200
    assert "cancelled" in res_cancel.json()["message"].lower()


def test_redeem_voucher_valid_and_invalid(client_and_storage):
    client, storage = client_and_storage

    # 1. Invalid code -> 400
    res_inv = client.post(
        "/api/v1/subscription/redeem", json={"voucher_code": "INVALID_CODE"}
    )
    assert res_inv.status_code == 400

    # 2. Valid code -> 200
    res_val = client.post(
        "/api/v1/subscription/redeem", json={"voucher_code": "BETA_PRO_2026"}
    )
    assert res_val.status_code == 200
    assert res_val.json()["tier"] == "pro"
    assert res_val.json()["days_granted"] == 90
