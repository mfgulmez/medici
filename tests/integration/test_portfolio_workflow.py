from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import AssetType, TradeAction
from src.market.cache import MarketCache
from src.market.service import MarketDataService
from src.portfolio.tracker import PortfolioTracker
from src.portfolio.valuator import PortfolioValuator


def test_portfolio_full_lifecycle(db_adapter):
    """
    Integration test for Portfolio lifecycle:
    1. Initial cash deposit in SQLite.
    2. Record BUY trade via PortfolioTracker (deducts cash, creates holding in SQLite).
    3. Valuate portfolio via PortfolioValuator with simulated MarketDataService.
    4. Generate portfolio snapshot and save to SQLite.
    5. Record SELL trade (valörlü) and check pending settlements in SQLite.
    """
    # Step 1: Deposit Cash
    db_adapter.set_cash_balance(Decimal("100000.00"))
    assert db_adapter.get_cash_balance() == Decimal("100000.00")

    # Step 2: Record BUY trade
    tracker = PortfolioTracker(db_adapter)
    trade1 = tracker.record_trade(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        action=TradeAction.BUY,
        quantity=Decimal("1000"),
        price=Decimal("25.00"),
        notes="Initial BUY of TIE Fund",
        timestamp=datetime.now(UTC),
    )

    assert trade1.asset_code == "TIE"
    # Cash should be reduced by 1000 * 25 = 25000 -> 75000 left
    assert db_adapter.get_cash_balance() == Decimal("75000.00")

    # Check holding in DB
    holding = db_adapter.get_holding("TIE")
    assert holding is not None
    assert holding.quantity == Decimal("1000")
    assert holding.cost_basis == Decimal("25.00")

    # Step 3: Valuate Portfolio
    mock_tefas = MagicMock()
    mock_tefas.get_fund_price.return_value = Decimal(
        "30.00"
    )  # Price increased from 25 to 30!
    mock_tcmb = MagicMock()
    mock_tcmb.get_exchange_rate.return_value = Decimal("35.00")
    mock_gold = MagicMock()

    market_service = MarketDataService(
        mock_tefas, mock_tcmb, mock_gold, MarketCache(), tracked_funds=["TIE"]
    )
    valuator = PortfolioValuator(tracker, market_service, db_adapter)

    summary = valuator.get_portfolio_summary()
    # TIE value = 1000 * 30 = 30000. Cash = 75000. Total = 105000!
    assert summary.total_value == Decimal("105000.00")
    assert summary.total_cost == Decimal("25000.00")
    assert summary.total_return == Decimal("5000.00")  # 30000 - 25000
    assert summary.total_return_pct == pytest.approx(0.20)  # 20% gain on TIE

    # Step 4: Snapshot and storage
    snapshot = valuator.get_portfolio_snapshot()
    assert snapshot.total_value == Decimal("105000.00")
    db_adapter.save_portfolio_snapshot(snapshot)

    saved_snapshots = db_adapter.get_portfolio_snapshots()
    assert len(saved_snapshots) >= 1
    assert saved_snapshots[-1].total_value == Decimal("105000.00")

    # Step 5: Record valörlü SELL trade
    # Sell 400 shares of TIE at 30.00
    tracker.record_trade(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        action=TradeAction.SELL,
        quantity=Decimal("400"),
        price=Decimal("30.00"),
        notes="Partial profit taking",
        timestamp=datetime.now(UTC),
    )

    # Holding should now be 600
    holding_after = db_adapter.get_holding("TIE")
    assert holding_after.quantity == Decimal("600")

    # Because TIE has sell_valor_days == 2, cash proceeds (400 * 30 = 12000) go to pending settlements!
    # Cash should still be 75000
    assert db_adapter.get_cash_balance() == Decimal("75000.00")

    pending = db_adapter.get_pending_settlements()
    assert len(pending) == 1
    assert Decimal(str(pending[0]["amount"])) == Decimal("12000.00")
    assert pending[0]["asset_code"] == "TIE"


def test_portfolio_sync_trade_with_low_cash(db_adapter):
    """Verify that is_sync=True allows recording trades when cash is lower than trade cost."""
    db_adapter.set_cash_balance(Decimal("50.00"))
    tracker = PortfolioTracker(db_adapter)

    # Buy 10 shares @ 100.00 = 1000.00 total cost with only 50.00 cash
    trade = tracker.record_trade(
        asset_code="TI1",
        asset_type=AssetType.MONEY_MARKET,
        action=TradeAction.BUY,
        quantity=Decimal("10"),
        price=Decimal("100.00"),
        notes="Approved sync: browser",
        is_sync=True,
    )

    assert trade.asset_code == "TI1"
    # Cash balance remains unchanged because sync handles cash independently
    assert db_adapter.get_cash_balance() == Decimal("50.00")
    holding = db_adapter.get_holding("TI1")
    assert holding is not None
    assert holding.quantity == Decimal("10")
    assert holding.cost_basis == Decimal("100.00")
