"""Integration tests for FastAPI endpoints running against a real SQLite database adapter."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.config import AppConfig
from src.dashboard.api import router
from src.dashboard.deps import (
    get_config,
    get_market_service,
    get_portfolio_tracker,
    get_portfolio_valuator,
    get_rebalancer,
    get_signal_engine,
    get_storage,
)
from src.market.adapters.gold_adapter import GoldAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.tefas_adapter import TEFASAdapter
from src.market.cache import MarketCache
from src.market.service import MarketDataService
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.portfolio.rebalancer import Rebalancer
from src.portfolio.tracker import PortfolioTracker
from src.portfolio.valuator import PortfolioValuator
from src.signals.engine import SignalEngine
from src.signals.rules import DipBuyRule


@pytest.fixture
def real_api_client(tmp_path):
    """Provides FastAPI TestClient connected to a real SQLite database."""
    db_path = str(tmp_path / "test_api_full.db")
    storage = SQLiteAdapter(db_path)

    config = AppConfig()
    tefas = TEFASAdapter()
    tcmb = TCMBAdapter()
    gold = GoldAdapter(tcmb_adapter=tcmb)
    cache = MarketCache(default_ttl=3600)
    market_service = MarketDataService(tefas=tefas, tcmb=tcmb, gold=gold, cache=cache)
    tracker = PortfolioTracker(storage=storage)
    valuator = PortfolioValuator(
        tracker=tracker, market_data=market_service, storage=storage
    )
    rebalancer = Rebalancer(config=config.portfolio)
    signal_engine = SignalEngine(rules=[DipBuyRule()], storage=storage)

    app = FastAPI()
    app.include_router(router, prefix="/api")

    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_config] = lambda: config
    app.dependency_overrides[get_market_service] = lambda: market_service
    app.dependency_overrides[get_portfolio_valuator] = lambda: valuator
    app.dependency_overrides[get_portfolio_tracker] = lambda: tracker
    app.dependency_overrides[get_rebalancer] = lambda: rebalancer
    app.dependency_overrides[get_signal_engine] = lambda: signal_engine

    client = TestClient(app)
    yield client, storage
    storage.close()


@pytest.mark.integration
def test_full_portfolio_api_flow(real_api_client):
    """Test portfolio retrieval and performance history endpoints."""
    client, storage = real_api_client

    # Retrieve Portfolio Summary
    resp = client.get("/api/portfolio")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_value" in data
    assert "holdings" in data

    # Retrieve Performance History
    resp = client.get("/api/performance")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.integration
def test_full_signals_api_flow(real_api_client):
    """Test signal generation endpoint with real storage."""
    client, storage = real_api_client

    # Request active signals
    resp = client.get("/api/signals")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
