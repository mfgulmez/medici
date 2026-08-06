from unittest.mock import MagicMock
from decimal import Decimal
from datetime import datetime, timedelta
import pytest

from src.core.models import (
    Holding,
    Trade,
    Signal,
    PortfolioSnapshot,
    AssetType,
    TradeAction,
    SignalType,
)
from src.persistence.repository import Repository


def test_get_current_portfolio():
    storage = MagicMock()
    holding = Holding(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("100"),
        cost_basis=Decimal("10"),
        purchase_date=datetime.now(),
    )
    storage.get_holdings.return_value = [holding]

    repo = Repository(storage)
    res = repo.get_current_portfolio()
    assert len(res) == 1
    assert res[0].asset_code == "TIE"


def test_get_trade_history():
    storage = MagicMock()
    t1 = Trade(
        id="1",
        asset_code="A",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("1"),
        price=Decimal("1"),
        date=datetime(2026, 1, 1),
    )
    t2 = Trade(
        id="2",
        asset_code="B",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("1"),
        price=Decimal("1"),
        date=datetime(2026, 1, 2),
    )
    storage.get_trades.return_value = [t1, t2]

    repo = Repository(storage)
    # limit to 1, should return t2 (newer)
    res = repo.get_trade_history(limit=1)
    assert len(res) == 1
    assert res[0].id == "2"


def test_get_latest_prices():
    storage = MagicMock()
    storage.get_latest_price.side_effect = lambda code: (
        Decimal("100") if code == "A" else None
    )

    repo = Repository(storage)
    res = repo.get_latest_prices(["A", "B"])

    assert len(res) == 1
    assert res["A"] == Decimal("100")


def test_get_active_signals():
    storage = MagicMock()
    s1 = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="A",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
        is_active=True,
    )
    s2 = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="B",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
        is_active=False,
    )
    storage.get_signals.return_value = [s1, s2]

    repo = Repository(storage)
    res = repo.get_active_signals()
    assert len(res) == 1
    assert res[0].asset_code == "A"


def test_get_portfolio_value_history():
    storage = MagicMock()
    now = datetime.now()
    snap1 = PortfolioSnapshot(
        timestamp=now - timedelta(days=40),
        total_value=Decimal("100"),
        holdings={},
        allocation={},
        daily_pnl=Decimal("0"),
    )
    snap2 = PortfolioSnapshot(
        timestamp=now - timedelta(days=10),
        total_value=Decimal("200"),
        holdings={},
        allocation={},
        daily_pnl=Decimal("0"),
    )
    storage.get_portfolio_snapshots.return_value = [snap1, snap2]

    repo = Repository(storage)
    res = repo.get_portfolio_value_history(days=30)

    assert len(res) == 1
    assert res[0].total_value == Decimal("200")
