import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.portfolio.kill_switch import KillSwitchManager


@pytest.fixture
def kill_switch_client():
    app = FastAPI()
    app.include_router(router, prefix="/api")
    ks = KillSwitchManager()
    app.state.kill_switch = ks
    return TestClient(app), ks


@pytest.mark.integration
def test_kill_switch_api_trip_and_reset(kill_switch_client):
    client, ks = kill_switch_client

    # 1. Get initial status
    get_resp = client.get("/api/portfolio/kill-switch")
    assert get_resp.status_code == 200
    assert get_resp.json()["is_tripped"] is False

    # 2. Trip kill switch
    trip_resp = client.post(
        "/api/portfolio/kill-switch",
        json={"tripped": True, "reason": "Market anomaly detected"},
    )
    assert trip_resp.status_code == 200
    trip_data = trip_resp.json()
    assert trip_data["is_tripped"] is True
    assert trip_data["reason"] == "Market anomaly detected"

    # 3. Reset kill switch
    reset_resp = client.post(
        "/api/portfolio/kill-switch",
        json={"tripped": False},
    )
    assert reset_resp.status_code == 200
    assert reset_resp.json()["is_tripped"] is False
