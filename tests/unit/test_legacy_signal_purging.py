import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.models import (
    AssetTaxonomy,
    Signal,
    SignalType,
    StrategyProfile,
    StrategyProfileStatus,
    TradeAction,
)
from src.dashboard.api import router
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.portfolio.models import PortfolioSummary
from src.portfolio.rebalancer import Rebalancer
from src.portfolio.valuator import PortfolioValuator
from src.services.signals import SignalApplicationService
from src.signals.engine import SignalEngine
from src.signals.profile_provider import DatabaseStrategyProfileProvider
from src.signals.rules import StrategyRules


class DummyMarket:
    def get_stock_price(self, code: str):
        return 100.0

    def get_fund_price(self, code: str):
        return 10.0


class DummyValuator(PortfolioValuator):
    def __init__(self):
        self._market = DummyMarket()

    def get_portfolio_summary(self) -> PortfolioSummary:
        return PortfolioSummary(
            total_value=Decimal("100000"),
            total_cost=Decimal("90000"),
            total_return=Decimal("10000"),
            total_return_pct=11.11,
            holdings=[],
            allocation={},
            cash_balance=Decimal("20000"),
        )


@pytest.fixture
def setup_legacy_db(tmp_path):
    db_file = str(tmp_path / "test_legacy_signals.db")
    adapter = SQLiteAdapter(db_file)
    repo = StrategyProfileRepository(adapter)
    provider = DatabaseStrategyProfileProvider(repo)
    engine = SignalEngine(
        rules=StrategyRules(),
        storage=adapter,
        profile_provider=provider,
    )

    class DummyConfig:
        targets = []
        rebalance_drift_threshold = 0.05
        max_position_size = 0.30

    valuator = DummyValuator()
    rebalancer = Rebalancer(config=DummyConfig())
    signal_service = SignalApplicationService(
        engine=engine,
        storage=adapter,
        valuator=valuator,
        rebalancer=rebalancer,
    )

    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.state.storage = adapter
    app.state.signal_engine = engine
    app.state.portfolio_valuator = valuator
    app.state.rebalancer = rebalancer
    app.state.signal_service = signal_service
    app.state.strategy_profile_repo = repo
    app.state.profile_provider = provider

    return adapter, repo, provider, engine, signal_service, TestClient(app)


@pytest.mark.unit
def test_legacy_unassigned_signals_purged_when_active_profile_exists(setup_legacy_db):
    adapter, repo, provider, engine, signal_service, client = setup_legacy_db

    # 1. Setup active profile for BIST_EQUITY
    active_profile = StrategyProfile(
        id="strat_bist_active_prod",
        name="BIST Active Prod",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 25},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(active_profile)

    # 2. Seed pre-existing legacy signal created before strategy pipeline (strategy_profile_id is None)
    legacy_sig = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="THYAO",
        action=TradeAction.BUY,
        confidence=80,
        message="Legacy unassigned signal",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id=None,  # Pre-pipeline signal
    )
    emergency_sig = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.STOP_LOSS,
        asset_code="THYAO",
        action=TradeAction.SELL,
        confidence=95,
        message="Pre-pipeline Stop Loss",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id=None,  # Emergency signal
    )
    valid_new_sig = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="GARAN",
        action=TradeAction.BUY,
        confidence=85,
        message="Valid active profile signal",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_active_prod",  # Matches active profile
    )

    adapter.save_signal(legacy_sig)
    adapter.save_signal(emergency_sig)
    adapter.save_signal(valid_new_sig)

    # 3. Call engine.get_active_signals()
    active_sigs = engine.get_active_signals()
    active_ids = {s.id for s in active_sigs}

    # ASSERTION 1: Legacy signal with None profile ID must be purged/inactive because an active profile exists for BIST_EQUITY
    assert legacy_sig.id not in active_ids, (
        "Legacy unassigned signal should be purged when an active profile exists"
    )

    # ASSERTION 2: Emergency STOP_LOSS signal must remain active regardless
    assert emergency_sig.id in active_ids, (
        "Emergency STOP_LOSS signal must remain active"
    )

    # ASSERTION 3: Valid signal matching active profile must remain active
    assert valid_new_sig.id in active_ids

    # 4. Check API endpoint /api/signals
    resp = client.get("/api/signals")
    assert resp.status_code == 200
    data = resp.json()

    # ASSERTION 4: API responses must serialize strategy_profile_id
    garan_sig = next((item for item in data if item["asset_code"] == "GARAN"), None)
    assert garan_sig is not None
    assert garan_sig.get("strategy_profile_id") == "strat_bist_active_prod", (
        "API must serialize strategy_profile_id"
    )
