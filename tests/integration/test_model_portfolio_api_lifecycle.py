from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def api_client(tmp_path: Path):
    db_file = str(tmp_path / "test_api_mp.db")
    storage = SQLiteAdapter(db_file)

    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.storage = storage

    return TestClient(app), storage


@pytest.mark.integration
def test_model_portfolio_api_lifecycle(api_client):
    client, storage = api_client

    # 1. Initially empty
    res = client.get("/api/portfolio/model-portfolios")
    assert res.status_code == 200
    data = res.json()
    assert data["items"] == []
    assert data["active_portfolio_id"] is None

    # 2. Get active when none active
    res_act = client.get("/api/portfolio/model-portfolios/active")
    assert res_act.status_code == 200
    assert res_act.json() is None

    # 3. Create Model Portfolio 1
    create_payload = {
        "name": "Dynamic Macro All-Weather",
        "source_study_id": "study_allweather_001",
        "taxonomy_bounds": {
            "EQUITY": {"min_weight": 0.20, "max_weight": 0.40},
            "GOLD": {"min_weight": 0.30, "max_weight": 0.50},
        },
        "asset_weights": {
            "GLD": {"target_weight": 0.40, "asset_type": "GOLD"},
            "THYAO": {"target_weight": 0.30, "asset_type": "EQUITY"},
            "TIV": {"target_weight": 0.30, "asset_type": "MONEY_MARKET"},
        },
        "rebalance_drift_threshold": 0.05,
        "is_active": False,
    }
    create_res = client.post("/api/portfolio/model-portfolios", json=create_payload)
    assert create_res.status_code == 200
    created_data = create_res.json()
    mp1_id = created_data["id"]
    assert created_data["name"] == "Dynamic Macro All-Weather"
    assert created_data["is_active"] is False
    assert "GLD" in created_data["asset_weights"]

    # 4. Activate MP 1
    act_res = client.post(f"/api/portfolio/model-portfolios/{mp1_id}/activate")
    assert act_res.status_code == 200
    assert act_res.json()["status"] == "success"
    assert act_res.json()["active_portfolio_id"] == mp1_id

    # 5. Verify active MP
    res_act = client.get("/api/portfolio/model-portfolios/active")
    assert res_act.status_code == 200
    active_data = res_act.json()
    assert active_data is not None
    assert active_data["id"] == mp1_id
    assert active_data["is_active"] is True

    # 6. Verify in list
    list_res = client.get("/api/portfolio/model-portfolios")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert len(list_data["items"]) == 1
    assert list_data["active_portfolio_id"] == mp1_id

    # 7. Delete MP 1
    del_res = client.delete(f"/api/portfolio/model-portfolios/{mp1_id}")
    assert del_res.status_code == 200
    assert del_res.json()["status"] == "success"

    # 8. Verify empty list again
    list_res_after = client.get("/api/portfolio/model-portfolios")
    assert list_res_after.json()["items"] == []
    assert list_res_after.json()["active_portfolio_id"] is None
