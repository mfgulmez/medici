from unittest.mock import MagicMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.deps import get_backtest_service, get_storage
from src.dashboard.routes.backtest import router as backtest_router
from src.services.backtest import BacktestService


def test_api_backtest_run_includes_attribution_and_tax_metrics():
    """Verify that POST /api/backtest/run response includes all performance attribution fields."""
    mock_service = MagicMock(spec=BacktestService)
    mock_storage = MagicMock()
    mock_storage.get_daily_quota_count.return_value = 0

    mock_result_data = {
        "status": "success",
        "message": "Backtest completed.",
        "result_id": "bt_test_123",
        "return_pct": 25.38,
        "pure_trading_return_pct": 25.38,
        "cash_yield_return_pct": 0.0,
        "pure_trading_sharpe": -9.40,
        "max_dd_pct": 2.02,
        "sharpe_ratio": -9.40,
        "sortino_ratio": -11.20,
        "calmar_ratio": 12.56,
        "total_stopaj_paid": 2198.83,
        "total_commissions_paid": 854.73,
        "tax_drag_pct": 7.57,
        "total_trades": 742,
        "daily_snapshots": [
            {"date": "2025-01-10", "total_value": 100000.0, "cash": 50000.0}
        ],
        "trade_log": [
            {
                "trade_date": "2025-01-10",
                "settlement_date": "2025-01-13",
                "asset_code": "TI3",
                "action": "SELL",
                "reason": "TRAILING_STOP",
                "quantity": 1981.67,
                "execution_price": 0.10885,
                "commission": 5.0,
                "stopaj": 20.0,
                "net_proceeds": 190.0,
                "pnl": 45.0,
                "pnl_pct": 4.5,
            }
        ],
    }

    mock_service.run_backtest.return_value = mock_result_data

    app = FastAPI()
    app.include_router(backtest_router, prefix="/api")
    app.dependency_overrides[get_backtest_service] = lambda: mock_service
    app.dependency_overrides[get_storage] = lambda: mock_storage

    client = TestClient(app)

    payload = {
        "start_date": "2025-01-01",
        "end_date": "2025-01-30",
        "initial_capital": 100000.0,
        "funds_to_trade": ["TI3", "USD"],
        "accrue_cash_yield": False,
    }

    response = client.post("/api/backtest/run", json=payload)

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert data["pure_trading_return_pct"] == 25.38
    assert data["cash_yield_return_pct"] == 0.0
    assert data["total_stopaj_paid"] == 2198.83
    assert data["total_commissions_paid"] == 854.73
    assert data["tax_drag_pct"] == 7.57

    # Verify trade log items contain settlement_date and stopaj
    assert len(data["trade_log"]) == 1
    trade = data["trade_log"][0]
    assert trade["settlement_date"] == "2025-01-13"
    assert trade["stopaj"] == 20.0
    assert trade["reason"] == "TRAILING_STOP"
