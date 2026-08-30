from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import AssetType, Holding, TradeAction
from src.portfolio.tracker import PortfolioTracker, _add_business_days


def test_add_business_days():
    # Friday Jan 2, 2026 + 1 business day -> Monday Jan 5, 2026
    start = datetime(2026, 1, 2, 10, 0, 0)
    res = _add_business_days(start, 1)
    assert res == "2026-01-05"

    # Friday + 2 business days -> Tuesday Jan 6, 2026
    res2 = _add_business_days(start, 2)
    assert res2 == "2026-01-06"


def test_process_pending_settlements():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)

    mock_storage.get_pending_settlements.return_value = [
        {"id": "p1", "settlement_date": "2026-01-01", "amount": "1500.00"},
        {"id": "p2", "settlement_date": "2026-01-05", "amount": "2000.00"},
    ]
    mock_storage.get_cash_balance.return_value = Decimal("500.00")

    # Process as of 2026-01-02 -> should settle p1 only
    settled = tracker.process_pending_settlements(datetime(2026, 1, 2, tzinfo=UTC))

    assert len(settled) == 1
    assert settled[0]["id"] == "p1"
    mock_storage.set_cash_balance.assert_called_once_with(Decimal("2000.00"))
    mock_storage.settle_pending_settlement.assert_called_once_with("p1")


def test_record_trade_buy_insufficient_cash():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    mock_storage.get_cash_balance.return_value = Decimal("100.00")

    with pytest.raises(ValueError, match="Yetersiz bakiye"):
        tracker.record_trade(
            "TIE",
            AssetType.FIXED_INCOME,
            TradeAction.BUY,
            Decimal("100"),
            Decimal("10.00"),
        )
    mock_storage.save_trade.assert_not_called()


def test_record_trade_buy_new_holding():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    mock_storage.get_cash_balance.return_value = Decimal("2000.00")
    mock_storage.get_holding.return_value = None

    trade = tracker.record_trade(
        "TIE", AssetType.FIXED_INCOME, TradeAction.BUY, Decimal("100"), Decimal("15.00")
    )

    assert trade.asset_code == "TIE"
    assert trade.quantity == Decimal("100")
    mock_storage.set_cash_balance.assert_called_with(Decimal("500.00"))
    mock_storage.save_holding.assert_called_once()
    saved_holding = mock_storage.save_holding.call_args[0][0]
    assert saved_holding.asset_code == "TIE"
    assert saved_holding.quantity == Decimal("100")
    assert saved_holding.cost_basis == Decimal("15.00")


def test_record_trade_buy_existing_holding_weighted_average():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    mock_storage.get_cash_balance.return_value = Decimal("5000.00")

    existing = Holding(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        quantity=Decimal("100"),
        cost_basis=Decimal("10.00"),
        purchase_date=datetime.now(UTC),
    )
    mock_storage.get_holding.return_value = existing

    tracker.record_trade(
        "TIE", AssetType.FIXED_INCOME, TradeAction.BUY, Decimal("100"), Decimal("20.00")
    )

    # Old: 100 * 10 = 1000. New: 100 * 20 = 2000. Total cost = 3000 / 200 = 15.00 cost basis
    mock_storage.save_holding.assert_called_once()
    updated_holding = mock_storage.save_holding.call_args[0][0]
    assert updated_holding.quantity == Decimal("200")
    assert updated_holding.cost_basis == Decimal("15.00")


def test_record_trade_sell_insufficient_holding():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    existing = Holding(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        quantity=Decimal("50"),
        cost_basis=Decimal("10.00"),
        purchase_date=datetime.now(UTC),
    )
    mock_storage.get_holding.return_value = existing

    with pytest.raises(ValueError, match="Insufficient quantity to sell"):
        tracker.record_trade(
            "TIE",
            AssetType.FIXED_INCOME,
            TradeAction.SELL,
            Decimal("100"),
            Decimal("12.00"),
        )
    mock_storage.save_trade.assert_not_called()


def test_record_trade_sell_no_holding():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    mock_storage.get_holding.return_value = None

    with pytest.raises(ValueError, match="Holding not found"):
        tracker.record_trade(
            "TIE",
            AssetType.FIXED_INCOME,
            TradeAction.SELL,
            Decimal("100"),
            Decimal("12.00"),
        )
    mock_storage.save_trade.assert_not_called()


def test_record_trade_sell_with_valor():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    existing = Holding(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        quantity=Decimal("100"),
        cost_basis=Decimal("10.00"),
        purchase_date=datetime.now(UTC),
    )
    mock_storage.get_holding.return_value = existing

    # TIE has sell_valor_days == 2 when asset_type is FIXED_INCOME
    tracker.record_trade(
        "TIE", AssetType.FIXED_INCOME, TradeAction.SELL, Decimal("40"), Decimal("12.00")
    )

    mock_storage.save_pending_settlement.assert_called_once()
    mock_storage.save_holding.assert_called_once()
    assert existing.quantity == Decimal("60")
    # Cash should NOT increase immediately for valörlü sell
    mock_storage.set_cash_balance.assert_not_called()


def test_record_trade_sell_t0_immediate():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    mock_storage.get_cash_balance.return_value = Decimal("1000.00")
    existing = Holding(
        asset_code="TIV",
        asset_type=AssetType.MONEY_MARKET,
        quantity=Decimal("100"),
        cost_basis=Decimal("10.00"),
        purchase_date=datetime.now(UTC),
    )
    mock_storage.get_holding.return_value = existing

    # TIV has sell_valor_days == 0
    tracker.record_trade(
        "TIV",
        AssetType.MONEY_MARKET,
        TradeAction.SELL,
        Decimal("100"),
        Decimal("15.00"),
    )

    # TIV has sell_valor_days == 0 and 10% stopaj on ₺500 gain (₺50 tax) -> net ₺1450 + ₺1000 = ₺2450
    mock_storage.set_cash_balance.assert_called_once_with(Decimal("2450.00"))
    mock_storage.delete_holding.assert_called_once_with("TIV")


def test_get_holdings_and_history():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)
    mock_storage.get_holdings.return_value = []
    mock_storage.get_trades.return_value = []

    assert tracker.get_holdings() == []
    assert tracker.get_trade_history() == []
    assert tracker.get_holding("TIE") == mock_storage.get_holding("TIE")


def test_sync_holding():
    mock_storage = MagicMock()
    tracker = PortfolioTracker(mock_storage)

    # Zero quantity -> delete
    tracker.sync_holding("TIE", AssetType.FIXED_INCOME, Decimal("0"))
    mock_storage.delete_holding.assert_called_once_with("TIE")

    # Existing holding update
    existing = Holding(
        asset_code="TIE",
        asset_type=AssetType.FIXED_INCOME,
        quantity=Decimal("50"),
        cost_basis=Decimal("10.00"),
        purchase_date=datetime.now(UTC),
    )
    mock_storage.get_holding.return_value = existing
    tracker.sync_holding(
        "TIE", AssetType.FIXED_INCOME, Decimal("150"), Decimal("12.00")
    )
    assert existing.quantity == Decimal("150")
    assert existing.cost_basis == Decimal("12.00")
    mock_storage.save_holding.assert_called()

    # New holding creation
    mock_storage.get_holding.return_value = None
    new_h = tracker.sync_holding(
        "NEWF", AssetType.FIXED_INCOME, Decimal("200"), Decimal("10.00")
    )
    assert new_h is not None
    assert new_h.asset_code == "NEWF"
    assert new_h.quantity == Decimal("200")
