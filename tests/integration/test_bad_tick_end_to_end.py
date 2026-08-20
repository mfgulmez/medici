from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.core.config import AppConfig
from src.core.models import PricePoint
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


def test_bad_tick_end_to_end_backtest_with_injected_anomalies(tmp_path):
    """Verify that BacktestEngine safely immunizes against multi-asset bad ticks during full backtest."""
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()
    mock_bist = MagicMock()

    data_loader = HistoricalDataLoader(
        mock_tefas, mock_gold, mock_tcmb, bist=mock_bist, cache_dir=str(tmp_path)
    )

    # Injected dirty history:
    # 1. GLD has a 99.98% drop on 2023-01-03 (US holiday glitch)
    mock_gold.get_gold_history.return_value = [
        PricePoint(date=date(2023, 1, 2), price=Decimal("1100.0")),
        PricePoint(date=date(2023, 1, 3), price=Decimal("0.1175")),
        PricePoint(date=date(2023, 1, 4), price=Decimal("1105.0")),
        PricePoint(date=date(2023, 1, 5), price=Decimal("1110.0")),
    ]

    # 2. THYAO has a +45% glitch on 2023-01-03
    mock_bist.get_stock_history.return_value = [
        PricePoint(date=date(2023, 1, 2), price=Decimal("140.0")),
        PricePoint(date=date(2023, 1, 3), price=Decimal("203.0")),
        PricePoint(date=date(2023, 1, 4), price=Decimal("142.0")),
        PricePoint(date=date(2023, 1, 5), price=Decimal("143.0")),
    ]

    # 3. IPB has a zero price tick on 2023-01-03
    mock_tefas.get_fund_history.return_value = [
        PricePoint(date=date(2023, 1, 2), price=Decimal("1.50")),
        PricePoint(date=date(2023, 1, 3), price=Decimal("0.0")),
        PricePoint(date=date(2023, 1, 4), price=Decimal("1.52")),
        PricePoint(date=date(2023, 1, 5), price=Decimal("1.53")),
    ]

    funds = ["GLD", "THYAO", "IPB"]
    config = BacktestConfig(
        start_date=date(2023, 1, 2),
        end_date=date(2023, 1, 5),
        initial_capital=Decimal("100000.0"),
        bist_commission_pct=Decimal("0.0005"),
        tefas_commission_pct=Decimal("0.0"),
        bist_slippage_pct=Decimal("0.001"),
    )

    rules = StrategyRules()
    signal_engine = SignalEngine(rules=rules, storage=MagicMock())
    allocator = PortfolioAllocator()
    app_config = AppConfig()

    data_loader.load_data(config.start_date, config.end_date, funds)

    engine = BacktestEngine(config, data_loader, signal_engine, allocator, app_config)
    result = engine.run(funds_to_trade=funds)

    assert result is not None
    # Portfolio must not experience a 10,000x artificial blown-up gain
    assert result.final_value < Decimal("150000.0")
    assert result.final_value > Decimal("80000.0")

    # Verify that anomalies were detected and logged
    assert len(data_loader.anomalies_detected) >= 3

    # Verify THYAO trades are strictly integer lots
    for trade in engine.oems.executed_trades:
        if trade.asset_code == "THYAO":
            assert trade.quantity % Decimal("1") == Decimal("0")
        if trade.asset_code == "GLD":
            assert trade.price > Decimal("500.0")
