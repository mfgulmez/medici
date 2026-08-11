from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

import jsonschema
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.models import AssetType, Signal, SignalType, TradeAction
from src.dashboard.api import router

PORTFOLIO_SCHEMA = {
    "type": "object",
    "required": [
        "total_value",
        "total_cost",
        "total_return",
        "total_return_pct",
        "holdings",
        "allocation",
        "cash_balance",
        "pending_cash",
        "pending_settlements",
    ],
    "properties": {
        "total_value": {"type": "string"},
        "total_cost": {"type": "string"},
        "total_return": {"type": "string"},
        "total_return_pct": {"type": "number"},
        "cash_balance": {"type": "string"},
        "pending_cash": {"type": "string"},
        "allocation": {"type": "object"},
        "pending_settlements": {"type": "array"},
        "holdings": {
            "type": "array",
            "items": {
                "type": "object",
                "required": [
                    "asset_code",
                    "asset_type",
                    "quantity",
                    "cost_basis",
                    "current_price",
                    "current_value",
                    "pnl",
                    "pnl_pct",
                    "weight",
                    "net_pnl",
                    "net_pnl_pct",
                ],
                "properties": {
                    "asset_code": {"type": "string"},
                    "asset_type": {"type": "string"},
                    "quantity": {"type": "string"},
                    "cost_basis": {"type": "string"},
                    "current_price": {"type": "string"},
                    "current_value": {"type": "string"},
                    "pnl": {"type": "string"},
                    "pnl_pct": {"type": "number"},
                    "weight": {"type": "number"},
                    "net_pnl": {"type": "string"},
                    "net_pnl_pct": {"type": "number"},
                },
            },
        },
    },
}

MARKET_SCHEMA = {
    "type": "object",
    "required": ["prices", "policy_rate", "last_updated"],
    "properties": {
        "prices": {"type": "object"},
        "policy_rate": {"type": "string"},
        "last_updated": {"type": "string"},
    },
}

SIGNALS_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": [
            "id",
            "signal_type",
            "asset_code",
            "action",
            "confidence",
            "message",
            "created_at",
            "is_active",
        ],
        "properties": {
            "id": {"type": "string"},
            "signal_type": {"type": "string"},
            "asset_code": {"type": "string"},
            "action": {"type": "string"},
            "confidence": {"type": "integer"},
            "message": {"type": "string"},
            "created_at": {"type": "string"},
            "is_active": {"type": "boolean"},
            "details": {"type": ["object", "null"]},
        },
    },
}

PERFORMANCE_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["timestamp", "total_value", "daily_pnl"],
        "properties": {
            "timestamp": {"type": "string"},
            "total_value": {"type": "string"},
            "daily_pnl": {"type": "string"},
        },
    },
}

SYNC_STATUS_SCHEMA = {
    "type": "object",
    "required": ["last_run", "config"],
    "properties": {
        "last_run": {
            "type": ["object", "null"],
            "properties": {
                "source": {"type": "string"},
                "status": {"type": "string"},
                "started_at": {"type": "string"},
                "completed_at": {"type": ["string", "null"]},
                "summary": {"type": "string"},
                "error_detail": {"type": ["string", "null"]},
            },
        },
        "config": {
            "type": "object",
            "required": [
                "imap_host",
                "imap_port",
                "imap_username",
                "auto_apply_trades",
                "email_sync_interval_minutes",
            ],
            "properties": {
                "imap_host": {"type": "string"},
                "imap_port": {"type": "integer"},
                "imap_username": {"type": "string"},
                "imap_password": {"type": "string"},
                "auto_apply_trades": {"type": "boolean"},
                "email_sync_interval_minutes": {"type": "integer"},
            },
        },
    },
}


@pytest.fixture
def client_for_contracts():
    app = FastAPI()
    app.include_router(router, prefix="/api")

    mock_valuator = MagicMock()
    mock_signal_engine = MagicMock()
    mock_storage = MagicMock()
    mock_market_service = MagicMock()
    mock_tracker = MagicMock()
    mock_rebalancer = MagicMock()
    mock_config = MagicMock()
    mock_kap_adapter = MagicMock()
    mock_kap_analyzer = MagicMock()
    mock_notif = MagicMock()
    mock_market_service.get_exchange_rate.return_value = Decimal("34.50")
    mock_market_service.get_gold_price.return_value = Decimal("2800.00")
    mock_market_service.get_policy_rate.return_value = Decimal("50.00")
    mock_storage.get_cash_balance.return_value = Decimal("5000.50")
    mock_signal_engine.get_active_signals.return_value = []
    mock_storage.get_pending_settlements.return_value = []
    mock_trade_obj = MagicMock()
    mock_trade_obj.id = "trade-123"
    mock_tracker.record_trade.return_value = mock_trade_obj
    mock_rebalancer.generate_rebalance_orders.return_value = []

    mock_rebalancer._get_class_targets.return_value = {}
    mock_rebalancer.get_effective_allocation.return_value = {}
    mock_rebalancer._build_type_map.return_value = {}
    mock_rebalancer._group_by_class.return_value = {}

    mock_summary = MagicMock()
    mock_summary.total_value = Decimal("150000.00")
    mock_summary.total_cost = Decimal("100000.00")
    mock_summary.total_return = Decimal("50000.00")
    mock_summary.total_return_pct = 50.0
    mock_summary.cash_balance = Decimal("10000.00")
    mock_summary.pending_cash = Decimal("0.00")
    mock_summary.allocation = {"EQUITY": 80.0, "CASH": 20.0}

    mock_holding_summary = MagicMock()
    mock_holding_summary.asset_code = "THYAO"
    mock_holding_summary.asset_type = AssetType.EQUITY
    mock_holding_summary.quantity = Decimal("100")
    mock_holding_summary.cost_basis = Decimal("200.00")
    mock_holding_summary.current_price = Decimal("280.00")
    mock_holding_summary.current_value = Decimal("28000.00")
    mock_holding_summary.pnl = Decimal("8000.00")
    mock_holding_summary.pnl_pct = 40.0
    mock_holding_summary.weight = 20.0
    mock_holding_summary.net_pnl = Decimal("8000.00")
    mock_holding_summary.net_pnl_pct = 40.0
    mock_holding_summary.buy_valor_days = 2
    mock_holding_summary.sell_valor_days = 2
    mock_holding_summary.stopaj_rate = Decimal("0.0")

    mock_summary.holdings = [mock_holding_summary]
    mock_valuator.get_portfolio_summary.return_value = mock_summary
    mock_valuator._market.get_stock_price.return_value = Decimal("0")
    mock_valuator._market.get_fund_price.return_value = Decimal("0")
    mock_storage.get_pending_settlements.return_value = []

    mock_market_service.get_market_summary.return_value = {
        "THYAO": Decimal("280.00"),
        "policy_rate": Decimal("50.0"),
        "last_updated": datetime.now(),
    }

    sig = Signal(
        id="sig-101",
        asset_code="THYAO",
        signal_type=SignalType.RSI,
        action=TradeAction.BUY,
        confidence=85,
        message="RSI oversold",
        created_at=datetime.now(),
        is_active=True,
    )
    mock_signal_engine.get_active_signals.return_value = [sig]
    mock_storage.get_signals.return_value = [sig]

    snap = MagicMock()
    snap.timestamp = datetime.now()
    snap.total_value = Decimal("150000.00")
    snap.daily_pnl = Decimal("1500.00")
    mock_storage.get_portfolio_snapshots.return_value = [snap]

    mock_storage.get_latest_sync_log.return_value = None
    mock_storage.get_pending_trades.return_value = []

    mock_sync_log = MagicMock()
    mock_sync_log.source = "email"
    mock_sync_log.status = "success"
    mock_sync_log.started_at = datetime.now()
    mock_sync_log.completed_at = datetime.now()
    mock_sync_log.summary = "10 emails synced"
    mock_sync_log.error_detail = None
    mock_storage.get_sync_logs.return_value = [mock_sync_log]

    mock_config.sync.imap_host = "imap.example.com"
    mock_config.sync.imap_port = 993
    mock_config.sync.imap_username = "user@example.com"
    mock_config.sync.imap_password = "secret_password"
    mock_config.sync.auto_apply_trades = False
    mock_config.sync.email_sync_interval_minutes = 15

    from src.dashboard.deps import (
        get_config,
        get_kap_adapter,
        get_kap_analyzer,
        get_market_service,
        get_notification_service,
        get_portfolio_tracker,
        get_portfolio_valuator,
        get_rebalancer,
        get_signal_engine,
        get_storage,
    )

    app.dependency_overrides[get_portfolio_valuator] = lambda: mock_valuator
    app.dependency_overrides[get_signal_engine] = lambda: mock_signal_engine
    app.dependency_overrides[get_storage] = lambda: mock_storage
    app.dependency_overrides[get_market_service] = lambda: mock_market_service
    app.dependency_overrides[get_portfolio_tracker] = lambda: mock_tracker
    app.dependency_overrides[get_rebalancer] = lambda: mock_rebalancer
    app.dependency_overrides[get_config] = lambda: mock_config
    app.dependency_overrides[get_kap_adapter] = lambda: mock_kap_adapter
    app.dependency_overrides[get_kap_analyzer] = lambda: mock_kap_analyzer
    app.dependency_overrides[get_notification_service] = lambda: mock_notif

    return TestClient(app)


def test_portfolio_contract(client_for_contracts):
    res = client_for_contracts.get("/api/portfolio")
    assert res.status_code == 200
    data = res.json()
    jsonschema.validate(instance=data, schema=PORTFOLIO_SCHEMA)


def test_market_contract(client_for_contracts):
    res = client_for_contracts.get("/api/market")
    assert res.status_code == 200
    data = res.json()
    jsonschema.validate(instance=data, schema=MARKET_SCHEMA)


def test_signals_contract(client_for_contracts):
    res = client_for_contracts.get("/api/signals")
    assert res.status_code == 200
    data = res.json()
    jsonschema.validate(instance=data, schema=SIGNALS_SCHEMA)


def test_performance_contract(client_for_contracts):
    res = client_for_contracts.get("/api/performance")
    assert res.status_code == 200
    data = res.json()
    jsonschema.validate(instance=data, schema=PERFORMANCE_SCHEMA)


def test_sync_status_contract(client_for_contracts):
    res = client_for_contracts.get("/api/sync/status")
    assert res.status_code == 200
    data = res.json()
    jsonschema.validate(instance=data, schema=SYNC_STATUS_SCHEMA)


def test_sync_config_contract(client_for_contracts):
    res = client_for_contracts.get("/api/sync/config")
    assert res.status_code == 200
    data = res.json()
    assert "imap_host" in data
    assert "imap_port" in data


def test_balance_contract(client_for_contracts):
    res = client_for_contracts.get("/api/balance")
    assert res.status_code == 200
    data = res.json()
    assert "balance" in data


def test_trades_list_contract(client_for_contracts):
    res = client_for_contracts.get("/api/trades")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_record_trade_contract(client_for_contracts):
    res = client_for_contracts.post(
        "/api/trades",
        json={
            "asset_code": "THYAO",
            "asset_type": "EQUITY",
            "action": "BUY",
            "quantity": "10",
            "price": "280.0",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data.get("status") == "success"


def test_kap_disclosures_contract(client_for_contracts):
    res = client_for_contracts.get("/api/kap/disclosures")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

