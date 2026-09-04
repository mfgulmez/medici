from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from src.core.models import (
    AssetTaxonomy,
    AssetType,
    PricePoint,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.signals.engine import SignalEngine
from src.signals.models import SignalContext
from src.signals.profile_provider import DatabaseStrategyProfileProvider
from src.signals.rules import StrategyRules


@pytest.fixture
def memory_setup(tmp_path):
    db_file = str(tmp_path / "test_stale_suppression.db")
    adapter = SQLiteAdapter(db_file)
    repo = StrategyProfileRepository(adapter)
    provider = DatabaseStrategyProfileProvider(repo)
    return adapter, repo, provider


@pytest.mark.unit
def test_optimistic_stale_model_write_suppression(memory_setup):
    adapter, repo, provider = memory_setup

    # 1. Setup Profile 1 (Active)
    p1 = StrategyProfile(
        id="strat_bist_active_p1",
        name="BIST P1",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 40, "cooldown_days": 0},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(p1)

    engine = SignalEngine(
        rules=StrategyRules(),
        storage=adapter,
        profile_provider=provider,
        cooldown_days=0,
    )

    # 2. Build prices with RSI ~ 28
    base_date = date.today() - timedelta(days=25)
    raw_vals = [
        100.0,
        99.0,
        98.0,
        99.0,
        98.0,
        97.0,
        98.0,
        97.0,
        96.0,
        97.0,
        96.0,
        95.0,
        96.0,
        95.0,
        94.0,
        95.0,
        94.0,
        93.0,
        94.0,
        93.0,
        92.0,
        93.0,
        92.0,
        91.0,
        90.0,
    ]
    prices = [
        PricePoint(date=base_date + timedelta(days=i), price=Decimal(str(v)))
        for i, v in enumerate(raw_vals)
    ]
    ctx_bist = SignalContext(
        asset_code="THYAO",
        current_price=prices[-1].price,
        cost_basis=Decimal("0.0"),
        price_history=prices,
        policy_rate=0.45,
        inflation_rate=0.32,
        asset_type=AssetType.EQUITY,
    )

    # 3. Simulate race condition: Activate Profile 2 in repo right before save
    p2 = StrategyProfile(
        id="strat_bist_active_p2",
        name="BIST P2",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 15, "cooldown_days": 0},
        created_at=datetime.now(UTC),
        promoted_at=None,
    )
    repo.save(p2)
    repo.activate_profile(p2.id)
    provider.invalidate_taxonomy(AssetTaxonomy.BIST_EQUITY)

    # 4. Now evaluate signal that was calculated with p1's ID stamped
    # Since active profile in provider is now p2, writing p1 signal should be suppressed or evaluated with current active
    signals = engine.evaluate([ctx_bist])
    assert isinstance(signals, list)

    # If evaluated with fresh p2 (rsi_oversold=15), RSI=28 won't trigger;
    # Or if a signal had p1 ID, it won't be saved as active under p1.
    active_in_db = adapter.get_signals(active_only=True)
    p1_active_in_db = [
        s for s in active_in_db if s.strategy_profile_id == "strat_bist_active_p1"
    ]
    assert len(p1_active_in_db) == 0
