from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository


@pytest.fixture
def app_client(tmp_path):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    db_file = str(tmp_path / "test_api_strat.db")
    adapter = SQLiteAdapter(db_file)
    repo = StrategyProfileRepository(adapter)
    app.state.strategy_repo = repo
    return TestClient(app), repo


@pytest.mark.integration
def test_strategy_promotion_and_activation_flow(app_client):
    client, repo = app_client

    # 1. Mock optimizer store returning a valid study
    mock_study = {
        "id": "opt_study_101",
        "best_params": {
            "rsi_oversold": 22,
            "dip_buy_atr_multiplier": 2.40,
            "profit_take_atr_multiplier": 4.60,
        },
        "dsr_p_value": 0.002,
        "plateau_breadth": 0.95,
        "cliff_risk": 0.04,
        "request_params": {"funds_to_trade": ["TIV", "USD", "GLD"]},
    }

    with patch(
        "src.backtest.result_store.OptimizerResultStore.load", return_value=mock_study
    ):
        # Promote study to STAGED profile
        resp = client.post(
            "/api/strategies/promote/opt_study_101",
            json={
                "name": "Defensive Macro Q3 Candidate",
                "taxonomy": "DEFENSIVE_MACRO",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        profile_id = data["profile"]["id"]
        assert data["profile"]["status"] == "STAGED"
        assert data["profile"]["params"]["dip_buy_atr_multiplier"] == 2.40

        # List profiles
        list_resp = client.get("/api/strategies/profiles?taxonomy=DEFENSIVE_MACRO")
        assert list_resp.status_code == 200
        profiles = list_resp.json()
        assert len(profiles) >= 1

        # Activate profile
        act_resp = client.post(f"/api/strategies/activate/{profile_id}")
        assert act_resp.status_code == 200
        act_data = act_resp.json()
        assert act_data["profile"]["status"] == "ACTIVE"
