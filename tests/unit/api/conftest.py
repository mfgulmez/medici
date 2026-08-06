import pytest
from unittest.mock import MagicMock
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router
from src.core.ports import StoragePort, MarketDataPort, NotificationPort
from src.portfolio.valuator import PortfolioValuator
from src.portfolio.tracker import PortfolioTracker
from src.signals.engine import SignalEngine
from src.core.config import AppConfig
from src.market.adapters.kap_adapter import KAPAdapter
from src.signals.kap_analyzer import KAPAnalyzer
from src.market.service import MarketDataService
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.notifications.service import NotificationService
from src.portfolio.rebalancer import Rebalancer


@pytest.fixture
def full_api_client():
    app = FastAPI()
    app.include_router(router, prefix="/api")

    # LSP and ISP: Using spec to ensure mocks strictly adhere to contracts
    mock_valuator = MagicMock(spec=PortfolioValuator)
    mock_signal_engine = MagicMock(spec=SignalEngine)
    mock_storage = MagicMock(spec=SQLiteAdapter)
    mock_market_service = MagicMock(spec=MarketDataService)
    mock_tracker = MagicMock(spec=PortfolioTracker)
    mock_rebalancer = MagicMock(spec=Rebalancer)
    mock_config = MagicMock(spec=AppConfig)
    mock_kap_adapter = MagicMock(spec=KAPAdapter)
    mock_kap_analyzer = MagicMock(spec=KAPAnalyzer)
    mock_notif = MagicMock(spec=NotificationService)

    # Config setup
    mock_config.sync = MagicMock()
    mock_config.sync.imap_host = "imap.test.com"
    mock_config.sync.imap_password = "secretpassword"

    mock_config.kap = MagicMock()
    mock_config.kap.watched_tickers = ["THYAO", "TIE"]

    mock_config.signals = MagicMock()

    from src.dashboard.deps import (
        get_portfolio_valuator,
        get_signal_engine,
        get_storage,
        get_market_service,
        get_portfolio_tracker,
        get_rebalancer,
        get_config,
        get_kap_adapter,
        get_kap_analyzer,
        get_notification_service,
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

    client = TestClient(app)
    return client, {
        "valuator": mock_valuator,
        "signal_engine": mock_signal_engine,
        "storage": mock_storage,
        "market": mock_market_service,
        "tracker": mock_tracker,
        "rebalancer": mock_rebalancer,
        "config": mock_config,
        "kap_adapter": mock_kap_adapter,
        "kap_analyzer": mock_kap_analyzer,
        "notif": mock_notif,
    }
