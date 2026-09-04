from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

from src.core.models import Signal, SignalType, TradeAction
from src.portfolio.rebalancer import Rebalancer
from src.services.signals import SignalApplicationService


def test_get_trading_signals_and_rebalance_orders_mixed_types():
    """Verify SignalApplicationService handles string confidence and string prices gracefully without TypeError."""
    mock_engine = MagicMock()
    mock_storage = MagicMock()
    mock_valuator = MagicMock()
    mock_rebalancer = MagicMock()

    # Create signals where one has a string confidence and another has integer confidence
    sig1 = Signal(
        signal_type=SignalType.RSI,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence="80",  # String confidence from DB or rule
        message="RSI oversold",
        created_at=datetime.now(UTC),
        is_active=True,
    )
    sig2 = Signal(
        signal_type=SignalType.MACD_CROSSOVER,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=90,  # Integer confidence
        message="MACD bullish cross",
        created_at=datetime.now(UTC),
        is_active=True,
    )
    mock_engine.get_active_signals.return_value = [sig1, sig2]

    # Summary with allocation dictionary returning float
    mock_summary = MagicMock()
    mock_summary.total_value = Decimal("10000")
    mock_summary.holdings = []
    mock_summary.allocation = {"TIE": 0.15}
    mock_valuator.get_portfolio_summary.return_value = mock_summary

    # Market returns string price for stock
    mock_market = MagicMock()
    mock_market.get_stock_price.return_value = "52.50"
    mock_market.get_fund_price.return_value = "0"
    mock_valuator._market = mock_market

    mock_storage.get_cash_balance.return_value = Decimal("5000")
    mock_storage.get_pending_settlements.return_value = []
    mock_storage.get_trades.return_value = []

    mock_rebalancer.get_class_targets.return_value = {}
    mock_rebalancer.get_class_allocation.return_value = {}
    mock_rebalancer.generate_rebalance_orders.return_value = []

    service = SignalApplicationService(
        engine=mock_engine,
        storage=mock_storage,
        valuator=mock_valuator,
        rebalancer=mock_rebalancer,
    )

    trading_results, rebalance_results = (
        service.get_trading_signals_and_rebalance_orders()
    )

    assert len(trading_results) == 1
    # Deduplication selected sig2 (confidence 90 > "80")
    assert trading_results[0]["confidence"] == 90
    assert trading_results[0]["details"]["nav_price"] == 52.5


def test_signal_service_zero_rebalance_with_settings_json():
    """Verify SignalApplicationService produces 0 rebalance signals when settings.json is loaded and no ModelPortfolio is active."""
    from src.core.config import load_config
    from src.portfolio.models import PortfolioSummary

    config = load_config("config/settings.json")
    rebalancer = Rebalancer(config=config.portfolio)

    mock_engine = MagicMock()
    mock_engine.get_active_signals.return_value = []

    mock_storage = MagicMock()
    mock_storage.get_active_model_portfolio.return_value = None
    mock_storage.get_cash_balance.return_value = Decimal("0")
    mock_storage.get_pending_settlements.return_value = []
    mock_storage.get_trades.return_value = []

    mock_valuator = MagicMock()
    mock_valuator.get_portfolio_summary.return_value = PortfolioSummary(
        total_value=Decimal("10000"),
        total_cost=Decimal("10000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
        cash_balance=Decimal("0"),
    )

    service = SignalApplicationService(
        engine=mock_engine,
        storage=mock_storage,
        valuator=mock_valuator,
        rebalancer=rebalancer,
    )

    trading_results, rebalance_results = (
        service.get_trading_signals_and_rebalance_orders()
    )
    assert trading_results == []
    assert rebalance_results == []

