from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.models import ProductionGateReport
from src.dashboard.api import router


@pytest.mark.integration
def test_production_gate_api_endpoint():
    app = FastAPI()
    app.include_router(router, prefix="/api")

    mock_report = ProductionGateReport(
        is_production_ready=True,
        dsr_p_value=0.015,
        dsr_passed=True,
        wfe=0.62,
        wfe_passed=True,
        plateau_breadth=0.91,
        plateau_passed=True,
        cliff_risk=0.09,
        cliff_passed=True,
        trade_count=95,
        trade_count_passed=True,
        rejection_reasons=[],
    )

    with patch(
        "src.services.backtest.BacktestService.evaluate_production_gate",
        new_callable=AsyncMock,
        return_value=mock_report,
    ):
        with TestClient(app) as client:
            resp = client.get("/api/backtest/production-gate/opt_study_123")
            assert resp.status_code == 200
            data = resp.json()
            assert data["is_production_ready"] is True
            assert data["dsr_p_value"] == 0.015
            assert data["plateau_breadth"] == 0.91
            assert data["cliff_risk"] == 0.09
            assert data["trade_count"] == 95
