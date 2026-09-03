from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestConfig
from src.backtest.simulator import MockOEMS, MockStorage
from src.portfolio.tracker import PortfolioTracker


def test_settlement_date_bounding():
    """Verify calculate_settlement_date bounds settlement dates within [trade_date, trade_date + 5 business days]."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)
    mock_market = MagicMock()
    config = BacktestConfig(start_date=date(2025, 1, 1), end_date=date(2025, 12, 31))
    oems = MockOEMS(tracker, mock_market, config)

    trade_date = date(2025, 6, 26)  # Thursday
    # BIST Equity (T+2) -> Monday 2025-06-30
    equity_settle = oems.calculate_settlement_date(trade_date, "THYAO")
    assert equity_settle >= trade_date
    assert (
        equity_settle - trade_date
    ).days <= 7  # 2 business days is 4 calendar days over weekend

    # Spot (T+0) -> Same day
    spot_settle = oems.calculate_settlement_date(trade_date, "USD")
    assert spot_settle == trade_date

    # TEFAS Fund (T+1 to T+3)
    fund_settle = oems.calculate_settlement_date(trade_date, "TIV")
    assert fund_settle >= trade_date
    assert (fund_settle - trade_date).days <= 7


def test_oems_ex_date_order_purge():
    """Verify MockOEMS purges pending unexecuted orders for an asset on its ex-split date."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)
    mock_market = MagicMock()
    config = BacktestConfig(start_date=date(2025, 1, 1), end_date=date(2025, 12, 31))
    oems = MockOEMS(tracker, mock_market, config)

    # Add queued orders
    oems.pending_orders = [
        {"asset_code": "TI3", "order_type": "LIMIT", "limit_price": Decimal("1000.0")},
        {"asset_code": "USD", "order_type": "LIMIT", "limit_price": Decimal("35.0")},
    ]

    # Purge orders for TI3
    oems.purge_orders_for_asset("TI3")

    assert len(oems.pending_orders) == 1
    assert oems.pending_orders[0]["asset_code"] == "USD"
