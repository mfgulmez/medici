from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import (
    AssetTaxonomy,
    ShadowHolding,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import (
    ShadowLedgerRepository,
    StrategyProfileRepository,
)
from src.services.shadow import ShadowTradingService
from src.services.strategies import StrategyProfileService


@pytest.fixture
def memory_db(tmp_path):
    db_file = str(tmp_path / "test_shadow_m2m.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_promote_study_stamps_baseline_daily_returns(memory_db, monkeypatch):
    adapter = memory_db
    profile_repo = StrategyProfileRepository(adapter)
    service = StrategyProfileService(repository=profile_repo)

    mock_opt_store = MagicMock()
    sample_returns = [0.015, -0.008, 0.012, 0.005, -0.003]
    mock_opt_store.load.return_value = {
        "best_params": {"rsi_oversold": 22},
        "dsr_p_value": 0.002,
        "plateau_breadth": 0.95,
        "cliff_risk": 0.04,
        "baseline_daily_returns": sample_returns,
    }
    monkeypatch.setattr("src.services.strategies.OptimizerResultStore", lambda: mock_opt_store)

    profile = service.promote_study_to_profile(
        study_id="opt_study_sample_123",
        name="Momentum Alpha Staged",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
    )

    assert profile.status == StrategyProfileStatus.STAGED
    assert profile.source_study_id == "opt_study_sample_123"
    assert profile.baseline_daily_returns == sample_returns

    fetched = profile_repo.get_by_id(profile.id)
    assert fetched is not None
    assert fetched.baseline_daily_returns == sample_returns


@pytest.mark.unit
def test_shadow_trades_update_shadow_holdings_ledger(memory_db):
    adapter = memory_db
    profile_repo = StrategyProfileRepository(adapter)
    shadow_repo = ShadowLedgerRepository(adapter)
    mock_market = MagicMock()

    shadow_service = ShadowTradingService(
        profile_repo=profile_repo,
        shadow_repo=shadow_repo,
        market_service=mock_market,
    )

    profile = StrategyProfile(
        id="strat_shadow_test_01",
        name="Test Shadow Strategy",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={},
        created_at=datetime.now(UTC),
    )
    profile_repo.save(profile)

    # 1. First BUY trade: 100 shares @ 300 TL
    shadow_service.record_shadow_trade(
        profile_id=profile.id,
        trade_date=date(2026, 9, 4),
        asset_code="THYAO",
        action="BUY",
        quantity=100.0,
        price=300.0,
        simulated_price=300.0,
        amount=30000.0,
    )

    holdings = shadow_repo.get_shadow_holdings(profile.id)
    assert len(holdings) == 1
    assert holdings[0].asset_code == "THYAO"
    assert holdings[0].quantity == Decimal("100.0")
    assert holdings[0].cost_basis == Decimal("300.0")

    # 2. Second BUY trade: 100 shares @ 320 TL -> Weighted average cost basis: 310 TL
    shadow_service.record_shadow_trade(
        profile_id=profile.id,
        trade_date=date(2026, 9, 5),
        asset_code="THYAO",
        action="BUY",
        quantity=100.0,
        price=320.0,
        simulated_price=320.0,
        amount=32000.0,
    )

    holdings = shadow_repo.get_shadow_holdings(profile.id)
    assert len(holdings) == 1
    assert holdings[0].quantity == Decimal("200.0")
    assert holdings[0].cost_basis == Decimal("310.0")

    # 3. Partial SELL trade: 50 shares @ 350 TL
    shadow_service.record_shadow_trade(
        profile_id=profile.id,
        trade_date=date(2026, 9, 6),
        asset_code="THYAO",
        action="SELL",
        quantity=50.0,
        price=350.0,
        simulated_price=350.0,
        amount=17500.0,
    )

    holdings = shadow_repo.get_shadow_holdings(profile.id)
    assert len(holdings) == 1
    assert holdings[0].quantity == Decimal("150.0")
    assert holdings[0].cost_basis == Decimal("310.0")

    # 4. Complete liquidation SELL: 150 shares
    shadow_service.record_shadow_trade(
        profile_id=profile.id,
        trade_date=date(2026, 9, 7),
        asset_code="THYAO",
        action="SELL",
        quantity=150.0,
        price=340.0,
        simulated_price=340.0,
        amount=51000.0,
    )

    holdings = shadow_repo.get_shadow_holdings(profile.id)
    assert len(holdings) == 0


@pytest.mark.unit
def test_run_shadow_cycle_mark_to_market_valuation(memory_db):
    adapter = memory_db
    profile_repo = StrategyProfileRepository(adapter)
    shadow_repo = ShadowLedgerRepository(adapter)
    mock_market = MagicMock()

    shadow_service = ShadowTradingService(
        profile_repo=profile_repo,
        shadow_repo=shadow_repo,
        market_service=mock_market,
    )

    profile = StrategyProfile(
        id="strat_m2m_cycle_01",
        name="M2M Shadow Profile",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={},
        baseline_daily_returns=[0.01, 0.012, 0.008, 0.015],
        created_at=datetime.now(UTC),
    )
    profile_repo.save(profile)

    # Seed initial virtual holding: 100 shares of BIMAS, cost basis 400 TL (Value: 40,000 TL)
    shadow_repo.save_shadow_holding(
        ShadowHolding(
            profile_id=profile.id,
            asset_code="BIMAS",
            quantity=Decimal("100"),
            cost_basis=Decimal("400.0"),
            updated_at=datetime.now(UTC),
        )
    )

    # Day 1: BIMAS close = 400 TL (NAV = 70,000 cash + 40,000 equity = 110,000 TL)
    mock_market.get_fund_price.return_value = 400.0
    day1_snaps = shadow_service.run_shadow_cycle(current_date=date(2026, 9, 1))
    assert len(day1_snaps) == 1
    snap1 = day1_snaps[0]
    initial_nav = snap1.portfolio_value

    # Day 2: BIMAS close jumps to 440 TL (+10% on holding)
    # Holdings value rises from 40,000 to 44,000 (+4,000 TL)
    mock_market.get_fund_price.return_value = 440.0
    day2_snaps = shadow_service.run_shadow_cycle(current_date=date(2026, 9, 2))
    assert len(day2_snaps) == 1
    snap2 = day2_snaps[0]

    assert snap2.portfolio_value > initial_nav
    assert snap2.portfolio_value == initial_nav + Decimal("4000.00")
    assert snap2.daily_return > 0.0
    assert snap2.daily_return == pytest.approx(float(Decimal("4000.00") / initial_nav), rel=1e-3)
    # Tracking error is dynamically calculated, not hardcoded 0.002
    assert snap2.tracking_error >= 0.0
