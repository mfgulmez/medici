import uuid
from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.models import Signal, SignalType, TradeAction
from src.dashboard.api import router
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.services.strategies import StrategyProfileService
from src.signals.profile_provider import DatabaseStrategyProfileProvider


@pytest.fixture
def app_env(tmp_path):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    db_file = str(tmp_path / "test_pipeline_strat.db")
    adapter = SQLiteAdapter(db_file)
    repo = StrategyProfileRepository(adapter)
    provider = DatabaseStrategyProfileProvider(repo)
    service = StrategyProfileService(repository=repo, profile_provider=provider)

    app.state.storage = adapter
    app.state.strategy_repo = repo
    app.state.strategy_profile_repo = repo
    app.state.profile_provider = provider
    app.state.strategy_profile_service = service

    return TestClient(app), adapter, repo, service


@pytest.mark.integration
def test_strategy_activation_signal_lifecycle_pipeline(app_env):
    client, adapter, repo, service = app_env

    # 1. Seed legacy active signals for BIST_EQUITY under strat_p1
    sig_rsi = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="THYAO",
        action=TradeAction.BUY,
        confidence=80,
        message="Legacy RSI",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_p1",
    )
    sig_stop = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.STOP_LOSS,
        asset_code="THYAO",
        action=TradeAction.SELL,
        confidence=95,
        message="Emergency Trailing Stop",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_p1",
    )
    sig_gold = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="GLD",
        action=TradeAction.BUY,
        confidence=70,
        message="Gold Signal",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_gold",
    )
    adapter.save_signal(sig_rsi)
    adapter.save_signal(sig_stop)
    adapter.save_signal(sig_gold)
    assert len(adapter.get_signals(active_only=True)) == 3

    # 2. Promote study to STAGED
    mock_study = {
        "id": "opt_study_202",
        "best_params": {"rsi_oversold": 25, "dip_buy_atr_multiplier": 2.2},
        "dsr_p_value": 0.001,
        "plateau_breadth": 0.92,
        "cliff_risk": 0.03,
    }
    with patch(
        "src.backtest.result_store.OptimizerResultStore.load", return_value=mock_study
    ):
        promote_resp = client.post(
            "/api/strategies/promote/opt_study_202",
            json={
                "name": "BIST Production Candidate V2",
                "taxonomy": "BIST_EQUITY",
            },
        )
        assert promote_resp.status_code == 200
        p2_id = promote_resp.json()["profile"]["id"]

        # 3. Activate profile V2
        act_resp = client.post(f"/api/strategies/activate/{p2_id}")
        assert act_resp.status_code == 200
        act_data = act_resp.json()
        assert act_data["status"] == "success"
        assert act_data["retired_signals_count"] == 1  # sig_rsi retired

        # 4. Verify active signals in persistence
        active_sigs = {s.id: s for s in adapter.get_signals(active_only=True)}
        assert len(active_sigs) == 2
        assert sig_rsi.id not in active_sigs  # Retired!
        assert sig_stop.id in active_sigs  # Preserved emergency stop!
        assert sig_gold.id in active_sigs  # Preserved other taxonomy!

        # 5. Roll back BIST_EQUITY
        roll_resp = client.post("/api/strategies/rollback/BIST_EQUITY")
        assert roll_resp.status_code == 200
        roll_data = roll_resp.json()
        assert roll_data["status"] == "success"
