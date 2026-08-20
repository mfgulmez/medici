from datetime import date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.simulator import MockMarketService, MockOEMS, MockStorage
from src.core.models import AssetType, Holding, TradeAction
from src.portfolio.tracker import PortfolioTracker


def test_bist_equity_integer_lot_execution():
    """Verify BIST equities execute strictly in integer lot sizes (no fractional shares)."""
    storage = MockStorage()
    storage.cash_balance = Decimal("100000.0")
    tracker = PortfolioTracker(storage)

    mock_loader = MagicMock()
    # THYAO price = 144.13
    mock_loader.get_price.return_value = Decimal("144.13")
    mock_loader.get_volume.return_value = 1_000_000.0
    mock_loader.simulation_end_date = None

    market = MockMarketService(mock_loader)
    market.set_date(date(2023, 1, 17))

    mock_config = MagicMock()
    mock_config.bist_slippage_pct = Decimal("0.001")
    mock_config.bist_commission_pct = Decimal("0.0005")
    mock_config.tefas_commission_pct = Decimal("0.0")
    mock_config.simulate_valor = False
    mock_config.simulate_stopaj = False
    mock_config.allow_margin = False

    oems = MockOEMS(tracker, market, mock_config)

    # Attempt to execute fractional share 0.21096
    trade = oems.execute_trade(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("0.21096"),
    )
    # Should be rejected because < 1 lot
    assert trade is None

    # Attempt to execute 10.75 shares
    trade2 = oems.execute_trade(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("10.75"),
    )
    assert trade2 is not None
    assert trade2.quantity == Decimal("10")
    assert trade2.quantity % Decimal("1") == Decimal("0")


def test_dust_sweep_closes_full_position():
    """Verify that when a sell leaves micro-dust, OEMS sweeps 100% of the position."""
    storage = MockStorage()
    storage.cash_balance = Decimal("10000.0")
    tracker = PortfolioTracker(storage)

    # Initial holding: 10.0 shares of THYAO
    h = Holding(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("10.0"),
        cost_basis=Decimal("140.0"),
        purchase_date=datetime.now(),
    )
    storage.save_holding(h)

    mock_loader = MagicMock()
    mock_loader.get_price.return_value = Decimal("145.0")
    mock_loader.get_volume.return_value = 1_000_000.0
    mock_loader.simulation_end_date = None

    market = MockMarketService(mock_loader)
    market.set_date(date(2023, 1, 18))

    mock_config = MagicMock()
    mock_config.bist_slippage_pct = Decimal("0.001")
    mock_config.bist_commission_pct = Decimal("0.0005")
    mock_config.tefas_commission_pct = Decimal("0.0")
    mock_config.simulate_valor = False
    mock_config.simulate_stopaj = False
    mock_config.allow_margin = False

    oems = MockOEMS(tracker, market, mock_config)

    # Sell 9.6 shares -> would leave 0.4 shares (which is < 1 lot and < 100 TL dust)
    trade = oems.execute_trade(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        action=TradeAction.SELL,
        quantity=Decimal("9.6"),
    )
    assert trade is not None
    # Dust sweep should have closed all 10 shares
    assert trade.quantity == Decimal("10.0")
    assert tracker.get_holding("THYAO") is None
