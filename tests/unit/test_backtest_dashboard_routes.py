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

    def test_list_optimize_history(self, client, tmp_path):
        """GET /api/optimize/history should return saved optimizer studies."""
        from src.backtest.models import OptimizationResult
        from src.backtest.result_store import OptimizerResultStore
        from src.dashboard.deps import get_optimizer_store

        opt_store = OptimizerResultStore(base_dir=str(tmp_path / "opt_results"))
        res = OptimizationResult(
            best_params={"rsi_oversold": 25},
            best_score=2.34,
            objective="sharpe",
            method="grid",
            total_combinations_tested=20,
            execution_time_seconds=2.5,
        )
        study_id = opt_store.save(res, label="test_opt")

        client.app.dependency_overrides[get_optimizer_store] = lambda: opt_store
        try:
            response = client.get("/api/optimize/history")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert len(data["results"]) == 1
            assert data["results"][0]["id"] == study_id

            # Test GET /api/optimize/result/{id}
            detail_res = client.get(f"/api/optimize/result/{study_id}")
            assert detail_res.status_code == 200
            detail_data = detail_res.json()
            assert detail_data["status"] == "success"
            assert detail_data["result"]["best_score"] == pytest.approx(2.34, abs=0.01)

            # Test 404
            not_found = client.get("/api/optimize/result/nonexistent")
            assert not_found.status_code == 404

            # Test DELETE /api/optimize/result/{id}
            del_res = client.delete(f"/api/optimize/result/{study_id}")
            assert del_res.status_code == 200
            assert del_res.json()["status"] == "success"
            assert opt_store.load(study_id) is None

            # Test DELETE 404
            del_404 = client.delete(f"/api/optimize/result/{study_id}")
            assert del_404.status_code == 404
        finally:
            client.app.dependency_overrides.pop(get_optimizer_store, None)

    def test_delete_backtest_result(self, client, monkeypatch, populated_store):
        """DELETE /api/backtest/result/{id} should remove the backtest."""
        store, id1, id2 = populated_store
        monkeypatch.setattr(
            "src.backtest.result_store.BacktestResultStore", lambda: store
        )

        response = client.delete(f"/api/backtest/result/{id1}")
        assert response.status_code == 200
        assert response.json()["status"] == "success"
        assert store.load(id1) is None

        # Delete again -> 404
        del_404 = client.delete(f"/api/backtest/result/{id1}")
        assert del_404.status_code == 404

    def test_rename_backtest_result(self, client, monkeypatch, populated_store):
        """PATCH /api/backtest/result/{id}/rename should update the label."""
        store, id1, id2 = populated_store
        monkeypatch.setattr(
            "src.backtest.result_store.BacktestResultStore", lambda: store
        )

        response = client.patch(
            f"/api/backtest/result/{id1}/rename",
            json={"label": "renamed_run1"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["label"] == "renamed_run1"

        # Verify through list
        list_res = client.get("/api/backtest/history")
        results = list_res.json()["results"]
        matching = next(r for r in results if r["id"] == id1)
        assert matching["label"] == "renamed_run1"

        # Nonexistent -> 404
        bad_res = client.patch(
            "/api/backtest/result/nonexistent/rename",
            json={"label": "bad"},
        )
        assert bad_res.status_code == 404

    def test_rename_optimizer_result(self, client, tmp_path):
        """PATCH /api/optimize/result/{id}/rename should update optimizer label."""
        from src.backtest.models import OptimizationResult
        from src.backtest.result_store import OptimizerResultStore
        from src.dashboard.deps import get_optimizer_store

        opt_store = OptimizerResultStore(base_dir=str(tmp_path / "opt_results"))
        res = OptimizationResult(
            best_params={"rsi_oversold": 25},
            best_score=2.34,
            objective="sharpe",
            method="grid",
            total_combinations_tested=20,
            execution_time_seconds=2.5,
        )
        study_id = opt_store.save(res, label="initial_name")

        client.app.dependency_overrides[get_optimizer_store] = lambda: opt_store
        try:
            response = client.patch(
                f"/api/optimize/result/{study_id}/rename",
                json={"label": "new_opt_name"},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert data["label"] == "new_opt_name"

            # Check list
            list_res = client.get("/api/optimize/history")
            assert list_res.json()["results"][0]["label"] == "new_opt_name"

            # 404 on nonexistent
            bad_res = client.patch(
                "/api/optimize/result/nonexistent/rename",
                json={"label": "bad"},
            )
            assert bad_res.status_code == 404
        finally:
            client.app.dependency_overrides.pop(get_optimizer_store, None)



