import pytest
from unittest.mock import MagicMock
from decimal import Decimal
from src.core.models import TradeAction


def test_rebalance(full_api_client):
    client, mocks = full_api_client
    from src.portfolio.models import RebalanceOrder, PortfolioSummary

    mocks["valuator"].get_portfolio_summary.return_value = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("90000"),
        total_return=Decimal("10000"),
        total_return_pct=11.1,
        holdings=[],
        allocation={"TIE": 0.5},
        cash_balance=Decimal("5000"),
    )
    mocks["rebalancer"].check_drift.return_value = (True, 0.15)
    mocks["rebalancer"].generate_rebalance_orders.return_value = [
        RebalanceOrder(
            asset_code="TIE",
            action=TradeAction.BUY,
            amount=Decimal("1000"),
            current_weight=0.0,
            target_weight=0.1,
            reason="test",
        )
    ]
    res_reb = client.get("/api/rebalance")
    assert res_reb.status_code == 200
    assert len(res_reb.json()) == 1


def test_balance(full_api_client):
    client, mocks = full_api_client
    mocks["storage"].get_cash_balance.return_value = Decimal("5000")
    res_bal_get = client.get("/api/balance")
    assert res_bal_get.status_code == 200

    res_bal_post = client.post("/api/balance", json={"amount": "10000.50"})
    assert res_bal_post.status_code == 200


def test_trades(full_api_client):
    client, mocks = full_api_client
    trade_payload = {
        "asset_code": "TIE",
        "asset_type": "EQUITY",
        "action": "BUY",
        "quantity": "100",
        "price": "15.00",
        "notes": "test trade",
        "timestamp": "2026-01-01",
    }
    mocks["tracker"].record_trade.return_value = MagicMock(id="tr1")
    res_tr = client.post("/api/trades", json=trade_payload)
    assert res_tr.status_code == 200
