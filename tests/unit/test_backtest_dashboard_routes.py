"""
Unit tests for new backtest API endpoints (/backtest/history, /backtest/result/{id}, /backtest/compare, /backtest/export/csv, /backtest).
"""

import os
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from src.backtest.models import BacktestConfig, BacktestResult
from src.backtest.result_store import BacktestResultStore
from src.dashboard.routes.backtest import router as backtest_router
from src.dashboard.server import create_app


@pytest.fixture
def client(tmp_path):
    os.environ["DASHBOARD_PASSWORD"] = ""
    app = create_app(backtest_router)
    return TestClient(app)


@pytest.fixture
def populated_store(tmp_path):
    store = BacktestResultStore(base_dir=str(tmp_path / "bt_results"))
    cfg = BacktestConfig(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 6, 30),
        initial_capital=Decimal("50000"),
    )
    r1 = BacktestResult(
        config=cfg,
        final_value=Decimal("60000"),
        total_return_pct=20.0,
        max_drawdown_pct=5.0,
        sharpe_ratio=1.5,
        daily_snapshots=[],
        total_trades_executed=4,
    )
    r2 = BacktestResult(
        config=cfg,
        final_value=Decimal("70000"),
        total_return_pct=40.0,
        max_drawdown_pct=8.0,
        sharpe_ratio=2.2,
        daily_snapshots=[],
        total_trades_executed=8,
    )
    id1 = store.save(r1, label="run1")
    id2 = store.save(r2, label="run2")
    return store, id1, id2


class TestBacktestDashboardRoutes:
    def test_backtest_page_route(self, client):
        """GET /backtest should return HTML page."""
        response = client.get("/backtest")
        assert response.status_code == 200
        assert "html" in response.headers.get("content-type", "").lower()

    def test_list_history(self, client, monkeypatch, populated_store):
        """GET /api/backtest/history should return list of saved results."""
        store, id1, id2 = populated_store
        monkeypatch.setattr(
            "src.backtest.result_store.BacktestResultStore", lambda: store
        )

        response = client.get("/api/backtest/history")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["results"]) == 2

    def test_get_result_detail(self, client, monkeypatch, populated_store):
        """GET /api/backtest/result/{id} should return result json."""
        store, id1, id2 = populated_store
        monkeypatch.setattr(
            "src.backtest.result_store.BacktestResultStore", lambda: store
        )

        response = client.get(f"/api/backtest/result/{id1}")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["result"]["sharpe_ratio"] == pytest.approx(1.5, abs=0.01)

    def test_get_result_detail_not_found(self, client, monkeypatch, populated_store):
        """GET /api/backtest/result/invalid should return 404."""
        store, id1, id2 = populated_store
        monkeypatch.setattr(
            "src.backtest.result_store.BacktestResultStore", lambda: store
        )

        response = client.get("/api/backtest/result/nonexistent_id")
        assert response.status_code == 404

    def test_compare_results(self, client, monkeypatch, populated_store):
        """GET /api/backtest/compare?id1=X&id2=Y should return comparison delta."""
        store, id1, id2 = populated_store
        monkeypatch.setattr(
            "src.backtest.result_store.BacktestResultStore", lambda: store
        )

        response = client.get(f"/api/backtest/compare?id1={id1}&id2={id2}")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "comparison" in data
        assert data["comparison"]["delta"]["sharpe_ratio"] == pytest.approx(
            0.7, abs=0.01
        )

    def test_export_trades_csv(self, client):
        """POST /api/backtest/export/csv should return downloadable CSV."""
        trades_payload = {
            "trades": [
                {
                    "trade_date": "2025-01-10",
                    "settlement_date": "2025-01-12",
                    "asset_code": "TIE",
                    "action": "BUY",
                    "quantity": 100,
                    "execution_price": 10.5,
                    "commission": 1.0,
                    "stopaj": 0.0,
                    "net_proceeds": 1051.0,
                    "pnl": None,
                }
            ]
        }
        response = client.post("/api/backtest/export/csv", json=trades_payload)
        assert response.status_code == 200
        assert "text/csv" in response.headers.get("content-type", "").lower()
        content = response.text
        assert "TIE" in content
        assert "BUY" in content
