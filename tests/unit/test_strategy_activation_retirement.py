import uuid
from datetime import UTC, datetime

import pytest

from src.core.models import (
    AssetTaxonomy,
    Signal,
    SignalType,
    StrategyProfile,
    StrategyProfileStatus,
    TradeAction,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.services.strategies import StrategyProfileService
from src.signals.profile_provider import DatabaseStrategyProfileProvider


@pytest.fixture
def service_setup(tmp_path):
    db_file = str(tmp_path / "test_strat_retirement_svc.db")
    adapter = SQLiteAdapter(db_file)
    repo = StrategyProfileRepository(adapter)
    provider = DatabaseStrategyProfileProvider(repo)
    service = StrategyProfileService(repository=repo, profile_provider=provider)
    return adapter, repo, provider, service


@pytest.mark.unit
def test_activate_profile_retires_superseded_signals_and_invalidates_cache(
    service_setup,
):
    adapter, repo, provider, service = service_setup

    # 1. Setup Profile 1 (Active) and Profile 2 (Staged)
    p1 = StrategyProfile(
        id="strat_bist_p1",
        name="BIST Strategy P1",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 30},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    p2 = StrategyProfile(
        id="strat_bist_p2",
        name="BIST Strategy P2",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 20},
        created_at=datetime.now(UTC),
    )
    repo.save(p1)
    repo.save(p2)

    # Warm provider cache
    cached_p = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert cached_p is not None and cached_p.id == "strat_bist_p1"

    # 2. Seed active signals generated under Profile 1
    sig1 = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="THYAO",
        action=TradeAction.BUY,
        confidence=80,
        message="P1 RSI Signal",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_p1",
    )
    adapter.save_signal(sig1)
    assert len(adapter.get_signals(active_only=True)) == 1

    # 3. Activate Profile 2
    activated, retired_count = service.activate_profile_with_retirement("strat_bist_p2")
    assert activated.id == "strat_bist_p2"
    assert activated.status == StrategyProfileStatus.ACTIVE
    assert retired_count == 1

    # 4. Assert signal 1 is retired
    active_sigs = adapter.get_signals(active_only=True)
    assert len(active_sigs) == 0

    # 5. Assert cache was invalidated and re-fetches Profile 2
    cached_new = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert cached_new is not None and cached_new.id == "strat_bist_p2"


@pytest.mark.unit
def test_rollback_profile_retires_superseded_signals(service_setup):
    adapter, repo, provider, service = service_setup

    # 1. Setup Profile 1 (Archived) and Profile 2 (Active)
    p1 = StrategyProfile(
        id="strat_bist_p1",
        name="BIST Strategy P1",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ARCHIVED,
        params={"rsi_oversold": 30},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    p2 = StrategyProfile(
        id="strat_bist_p2",
        name="BIST Strategy P2",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 20},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(p1)
    repo.save(p2)

    # 2. Seed active signal under Profile 2
    sig2 = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="GARAN",
        action=TradeAction.BUY,
        confidence=85,
        message="P2 RSI Signal",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_p2",
    )
    adapter.save_signal(sig2)
    assert len(adapter.get_signals(active_only=True)) == 1

    # 3. Rollback BIST_EQUITY
    restored, retired_count = service.rollback_profile_with_retirement(
        AssetTaxonomy.BIST_EQUITY
    )
    assert restored.id == "strat_bist_p1"
    assert restored.status == StrategyProfileStatus.ACTIVE
    assert retired_count == 1

    # 4. Assert signal 2 is retired
    active_sigs = adapter.get_signals(active_only=True)
    assert len(active_sigs) == 0
