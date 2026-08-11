import os
from datetime import datetime
from decimal import Decimal

import pytest

from src.core.models import (
    AssetType,
    Holding,
    KAPDisclosure,
    PortfolioSnapshot,
    PriceSnapshot,
    Signal,
    SignalType,
    Trade,
    TradeAction,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.sync.models import PendingTrade, SyncLog


@pytest.fixture
def adapter(db_adapter):
    """Alias for centralized db_adapter fixture from conftest."""
    return db_adapter


def test_sqlite_adapter_implements_storage_port(db_adapter):
    """Verify that SQLiteAdapter fulfills all method contracts declared on StoragePort."""
    from src.core.ports import StoragePort

    for attr in dir(StoragePort):
        if not attr.startswith("_"):
            assert hasattr(
                db_adapter, attr
            ), f"SQLiteAdapter missing StoragePort method: {attr}"



def test_trade_persistence(adapter):
    trade = Trade(
        id="t1",
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
        price=Decimal("10.50"),
        date=datetime(2026, 1, 1, 10, 0, 0),
        notes="test trade",
    )
    adapter.save_trade(trade)
    trades = adapter.get_trades()
    assert len(trades) == 1
    assert trades[0].id == "t1"
    assert trades[0].asset_code == "TIE"
    assert trades[0].quantity == Decimal("100")


def test_holding_persistence(adapter):
    holding = Holding(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("100"),
        cost_basis=Decimal("10.50"),
        purchase_date=datetime(2026, 1, 1),
    )
    adapter.save_holding(holding)

    # Test get_holding
    h = adapter.get_holding("TIE")
    assert h is not None
    assert h.quantity == Decimal("100")

    # Test get_holdings
    holdings = adapter.get_holdings()
    assert len(holdings) == 1

    # Test update
    holding.quantity = Decimal("150")
    adapter.save_holding(holding)
    h2 = adapter.get_holding("TIE")
    assert h2.quantity == Decimal("150")

    # Test delete
    adapter.delete_holding("TIE")
    assert adapter.get_holding("TIE") is None


def test_price_snapshot_persistence(adapter):
    snap1 = PriceSnapshot(
        asset_code="TIE", price=Decimal("10.00"), timestamp=datetime(2026, 1, 1)
    )
    snap2 = PriceSnapshot(
        asset_code="TIE", price=Decimal("11.00"), timestamp=datetime(2026, 1, 2)
    )

    adapter.save_price_snapshot(snap1)
    adapter.save_price_snapshot(snap2)

    latest = adapter.get_latest_price("TIE")
    assert latest == Decimal("11.00")

    history = adapter.get_price_history(
        "TIE", datetime(2026, 1, 1), datetime(2026, 1, 3)
    )
    assert len(history) == 2


def test_signal_persistence(adapter):
    sig = Signal(
        id="s1",
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="buy",
        created_at=datetime(2026, 1, 1),
        is_active=True,
    )
    adapter.save_signal(sig)

    sigs = adapter.get_signals(active_only=True)
    assert len(sigs) == 1
    assert sigs[0].id == "s1"

    sig.is_active = False
    adapter.save_signal(sig)

    sigs_all = adapter.get_signals(active_only=False)
    assert len(sigs_all) == 1
    assert sigs_all[0].id == "s1"
    assert sigs_all[0].is_active is False


def test_cash_balance(adapter):
    bal = adapter.get_cash_balance()
    assert bal == Decimal("0")

    adapter.set_cash_balance(Decimal("1500.50"))
    assert adapter.get_cash_balance() == Decimal("1500.50")

    adapter.set_cash_balance(Decimal("2000.00"))
    assert adapter.get_cash_balance() == Decimal("2000.00")


def test_portfolio_snapshot(adapter):
    snap = PortfolioSnapshot(
        timestamp=datetime(2026, 1, 1),
        total_value=Decimal("1000"),
        holdings={"TIE": 10},
        allocation={"EQUITY": 1.0},
        daily_pnl=Decimal("10"),
    )
    adapter.save_portfolio_snapshot(snap)

    snaps = adapter.get_portfolio_snapshots()
    assert len(snaps) == 1
    assert snaps[0].total_value == Decimal("1000")


def test_sync_log(adapter):
    log = SyncLog(
        id="l1",
        source="email",
        status="success",
        started_at=datetime(2026, 1, 1),
        completed_at=datetime(2026, 1, 1),
        summary="ok",
        error_detail="",
    )
    adapter.save_sync_log(log)
    logs = adapter.get_sync_logs()
    assert len(logs) == 1


def test_pending_trade(adapter):
    trade = PendingTrade(
        id="pt1",
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
        price=Decimal("10.50"),
        date=datetime(2026, 1, 1),
        source="email",
        status="pending",
        created_at=datetime(2026, 1, 1),
    )
    adapter.save_pending_trade(trade)

    pending = adapter.get_pending_trades()
    assert len(pending) == 1

    adapter.update_pending_trade_status("pt1", "completed")
    assert len(adapter.get_pending_trades()) == 0


def test_kap_disclosure(adapter):
    disc = KAPDisclosure(
        id="k1",
        disclosure_index=123,
        stock_code="TIE",
        company_name="TIE",
        subject="Ozel",
        summary="Haber",
        publish_date=datetime(2026, 1, 1),
        disclosure_class="Ozel",
        event_type="Ozel",
        sentiment="BULLISH",
        impact_score=0.8,
        summary_tr="Haber",
        urgency="LOW",
        is_processed=False,
    )
    adapter.save_kap_disclosure(disc)

    discs = adapter.get_kap_disclosures()
    assert len(discs) == 1
    assert adapter.get_last_disclosure_index() == 123


def test_get_pending_cash_decimal_precision(adapter):
    adapter.save_pending_settlement(
        id="s1",
        trade_id="t1",
        asset_code="TIE",
        action="SELL",
        amount=Decimal("123456789.123456789123"),
        settlement_date="2026-01-02",
    )
    adapter.save_pending_settlement(
        id="s2",
        trade_id="t2",
        asset_code="TIE",
        action="SELL",
        amount=Decimal("0.876543210877"),
        settlement_date="2026-01-03",
    )
    pending_cash = adapter.get_pending_cash()
    assert pending_cash == Decimal("123456790.000000000000")


def test_batch_get_latest_prices(adapter):
    adapter.save_price_snapshot(
        PriceSnapshot(asset_code="TIE", price=Decimal("10.00"), timestamp=datetime(2026, 1, 1))
    )
    adapter.save_price_snapshot(
        PriceSnapshot(asset_code="TIE", price=Decimal("15.00"), timestamp=datetime(2026, 1, 2))
    )
    adapter.save_price_snapshot(
        PriceSnapshot(asset_code="MAC", price=Decimal("20.00"), timestamp=datetime(2026, 1, 1))
    )

    prices = adapter.get_latest_prices(["TIE", "MAC", "NON_EXISTENT"])
    assert prices == {"TIE": Decimal("15.00"), "MAC": Decimal("20.00")}


def test_schema_migrations_tracking(adapter):
    cur = adapter.conn.cursor()
    cur.execute("SELECT filename FROM schema_migrations ORDER BY filename ASC")
    rows = [r[0] for r in cur.fetchall()]
    assert "001_initial.sql" in rows
    assert "002_kap_disclosures.sql" in rows
    assert "003_pending_settlements.sql" in rows
    assert "004_indexes_and_fk_constraints.sql" in rows

    # Verify created indexes exist
    cur.execute("SELECT name FROM sqlite_master WHERE type='index'")
    indices = {r[0] for r in cur.fetchall()}
    assert "idx_signals_asset_action" in indices
    assert "idx_pending_trades_status_date" in indices
    assert "idx_sync_log_started_at" in indices
    assert "idx_pending_settlements_status_date" in indices


def test_run_maintenance(adapter):
    """Test that adapter.run_maintenance executes snapshot retention and incremental vacuum without error."""
    adapter.run_maintenance()


def test_mock_storage_substitutability():
    from src.backtest.simulator import MockStorage

    mock = MockStorage()
    holding = Holding(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("100"),
        cost_basis=Decimal("10.00"),
        purchase_date=datetime(2026, 1, 1),
    )
    mock.save_holding(holding)
    retrieved = mock.get_holding("TIE")
    assert retrieved is not None
    assert retrieved.quantity == Decimal("100")

    mock.update_pending_trade_status("pt1", "completed")


