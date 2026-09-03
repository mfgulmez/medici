from datetime import UTC, datetime

import pytest

from src.core.models import (
    AssetTaxonomy,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.services.strategies import StrategyProfileService
from src.signals.profile_provider import DatabaseStrategyProfileProvider


@pytest.fixture
def service_setup(tmp_path):
    db_file = str(tmp_path / "test_comp.db")
    adapter = SQLiteAdapter(db_file)
    repo = StrategyProfileRepository(adapter)
    provider = DatabaseStrategyProfileProvider(repo, cache_ttl_seconds=300.0)
    service = StrategyProfileService(repo, profile_provider=provider)
    return repo, provider, service


@pytest.mark.unit
def test_activation_triggers_cache_invalidation(service_setup):
    repo, provider, service = service_setup

    # 1. Create Profile 1 (ACTIVE) and Profile 2 (STAGED)
    p1 = StrategyProfile(
        id="strat_active_v1",
        name="BIST V1",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 30},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(p1)

    p2 = StrategyProfile(
        id="strat_staged_v2",
        name="BIST V2",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 20},
        created_at=datetime.now(UTC),
    )
    repo.save(p2)

    # 2. Warm cache with provider
    cached_p = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert cached_p is not None
    assert cached_p.id == "strat_active_v1"

    # 3. Activate p2 via StrategyProfileService
    service.activate_profile("strat_staged_v2")

    # 4. Invalidation should have evicted strat_active_v1 from cache, so next query loads strat_staged_v2
    fresh_p = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert fresh_p is not None
    assert fresh_p.id == "strat_staged_v2"
    assert fresh_p.params["rsi_oversold"] == 20


@pytest.mark.unit
def test_rollback_triggers_cache_invalidation(service_setup):
    repo, provider, service = service_setup

    p1 = StrategyProfile(
        id="strat_v1",
        name="BIST V1",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 30},
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(p1)

    p2 = StrategyProfile(
        id="strat_v2",
        name="BIST V2",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 20},
        created_at=datetime.now(UTC),
    )
    repo.save(p2)

    # Activate V2 (which archives V1)
    service.activate_profile("strat_v2")
    cached = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert cached is not None
    assert cached.id == "strat_v2"

    # Roll back to V1
    service.rollback_profile(AssetTaxonomy.BIST_EQUITY)

    rolled_p = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert rolled_p is not None
    assert rolled_p.id == "strat_v1"
