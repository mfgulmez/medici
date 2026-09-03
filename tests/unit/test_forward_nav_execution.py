from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.models import BacktestConfig
from src.backtest.simulator import MockOEMS, MockStorage
from src.core.models import AssetType, TradeAction
from src.portfolio.tracker import PortfolioTracker


@pytest.mark.unit
def test_forward_nav_execution_and_valor_queue():
    storage = MockStorage()
    tracker = PortfolioTracker(storage=storage)
    tracker.cash_balance = Decimal("100000.0")

    market = MagicMock()
    market.current_date = date(2026, 1, 5)
    market.get_latest_price.return_value = Decimal("10.0")

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 10),
        initial_capital=Decimal("100000.0"),
        simulate_valor=True,
        funds_to_trade=["TCD"],
    )

    oems = MockOEMS(tracker, market, config)

    # 1. Buy TCD
    trade = oems.execute_trade(
        asset_code="TCD",
        asset_type=AssetType.TEFAS_FUND,
        action=TradeAction.BUY,
        quantity=Decimal("1000.0"),
    )
    assert trade is not None
    assert trade.quantity == Decimal("1000.0")
    assert tracker.cash_balance == Decimal("90000.0")

    # 2. Sell TCD with Valör
    sell_trade = oems.execute_trade(
        asset_code="TCD",
        asset_type=AssetType.TEFAS_FUND,
        action=TradeAction.SELL,
        quantity=Decimal("1000.0"),
    )
    assert sell_trade is not None
    assert len(oems.pending_settlements) == 1
    assert oems.pending_settlements[0]["asset_code"] == "TCD"
    assert oems.pending_settlements[0]["amount"] == Decimal("10000.0")
    assert tracker.cash_balance == Decimal("90000.0")

    # 3. Release settlements
    settle_date = oems.pending_settlements[0]["settlement_date"]
    market.current_date = settle_date
    oems.process_settlements(settle_date)
    assert len(oems.pending_settlements) == 0
    assert tracker.cash_balance == Decimal("100000.0")
