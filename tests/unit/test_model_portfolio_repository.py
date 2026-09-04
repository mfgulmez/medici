from pathlib import Path

import pytest

from src.core.models import ModelPortfolio
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.model_portfolio_repository import ModelPortfolioRepository


@pytest.fixture
def memory_db(tmp_path: Path) -> SQLiteAdapter:
    db_file = str(tmp_path / "test_model_portfolio.db")
    return SQLiteAdapter(db_file)


@pytest.mark.unit
def test_model_portfolio_crud_and_activation(memory_db: SQLiteAdapter) -> None:
    repo = ModelPortfolioRepository(memory_db)

    # Initial state: no active model portfolio
    assert repo.get_active() is None
    assert repo.list_all() == []

    mp1 = ModelPortfolio(
        id="mp_conservative_01",
        name="Conservative Macro Envelope",
        source_study_id="opt_20260904_defensive",
        taxonomy_bounds={
            "EQUITY_GROWTH": {"min_weight": 0.10, "max_weight": 0.30},
            "DEFENSIVE_MACRO": {"min_weight": 0.40, "max_weight": 0.70},
        },
        asset_weights={
            "GLD": {"target_weight": 0.35, "taxonomy": "PRECIOUS_METALS"},
            "TIV": {"target_weight": 0.25, "taxonomy": "EQUITY_GROWTH"},
        },
        rebalance_drift_threshold=0.04,
        is_active=False,
    )
    repo.save(mp1)

    fetched = repo.get("mp_conservative_01")
    assert fetched is not None
    assert fetched.name == "Conservative Macro Envelope"
    assert fetched.source_study_id == "opt_20260904_defensive"
    assert fetched.taxonomy_bounds["DEFENSIVE_MACRO"]["min_weight"] == 0.40
    assert fetched.asset_weights["GLD"]["target_weight"] == 0.35
    assert fetched.rebalance_drift_threshold == 0.04
    assert fetched.is_active is False

    # Create second portfolio
    mp2 = ModelPortfolio(
        id="mp_aggressive_01",
        name="Aggressive Tactical Envelope",
        source_study_id=None,
        taxonomy_bounds={
            "EQUITY_GROWTH": {"min_weight": 0.50, "max_weight": 0.80},
        },
        asset_weights={
            "THYAO": {"target_weight": 0.40, "taxonomy": "EQUITY_GROWTH"},
        },
        rebalance_drift_threshold=0.05,
        is_active=False,
    )
    repo.save(mp2)

    all_portfolios = repo.list_all()
    assert len(all_portfolios) == 2

    # Activate mp1
    repo.activate("mp_conservative_01")
    active = repo.get_active()
    assert active is not None
    assert active.id == "mp_conservative_01"
    assert active.is_active is True

    # Activate mp2 -> atomic switch, mp1 deactivated
    repo.activate("mp_aggressive_01")
    active = repo.get_active()
    assert active is not None
    assert active.id == "mp_aggressive_01"
    assert active.is_active is True

    mp1_updated = repo.get("mp_conservative_01")
    assert mp1_updated is not None
    assert mp1_updated.is_active is False

    # Delete mp1
    repo.delete("mp_conservative_01")
    assert repo.get("mp_conservative_01") is None
    assert len(repo.list_all()) == 1
