from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.backtest.simulator import MockMarketService, MockOEMS, _is_tefas_fund
from src.core.models import AssetType, TradeAction


def test_tefas_namespaced_classification():
    """Verify that TEFAS:IPB and TEFAS:TIE are correctly classified as TEFAS funds with zero slippage and zero commission."""
    assert _is_tefas_fund("TEFAS:IPB") is True
    assert _is_tefas_fund("IPB") is True
    assert _is_tefas_fund("THYAO") is False

    tracker = MagicMock()
    tracker.cash_balance = Decimal("100000.0")
    tracker.get_holdings.return_value = []
    tracker._storage = MagicMock()
    tracker._storage.get_holdings.return_value = []

    market = MagicMock()
    market.get_latest_price.return_value = Decimal("10.0")
    market.current_date = date(2026, 1, 5)

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 10),
        bist_slippage_pct=Decimal("0.001"),
        bist_commission_pct=Decimal("0.0005"),
        tefas_commission_pct=Decimal("0.0"),
    )

    oems = MockOEMS(tracker, market, config)
    trade = oems.execute_trade(
        asset_code="TEFAS:IPB",
        asset_type=AssetType.TEFAS_FUND,
        action=TradeAction.BUY,
        quantity=Decimal("100"),
    )

    assert trade is not None
    assert trade.price == Decimal("10.0")  # No slippage
    assert oems.trade_records[0].commission == Decimal("0")  # No commission


def test_cash_yield_compounding_accuracy():
    """Verify that 40% annual rate compounded daily yields exactly 40% per annum over 365 days."""
    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        initial_capital=Decimal("100000.0"),
        accrue_cash_yield=True,
        cash_yield_annual_rate=0.40,
    )
    loader = HistoricalDataLoader(MagicMock(), MagicMock(), MagicMock())
    engine = BacktestEngine(config, loader, MagicMock(), MagicMock(), MagicMock())

    # Simulate 365 days of cash accrual
    engine._last_accrual_date = date(2026, 1, 1)
    for day_idx in range(2, 366):
        curr_d = date.fromordinal(date(2026, 1, 1).toordinal() + day_idx - 1)
        event = MagicMock()
        event.date = curr_d
        engine._process_market_event(event)

    final_cash = float(engine.tracker.cash_balance)
    total_yield_pct = (final_cash - 100000.0) / 100000.0
    # Should be close to 40% (0.40)
    assert abs(total_yield_pct - 0.40) < 0.01
