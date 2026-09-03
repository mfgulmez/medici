from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig


def test_backtest_engine_dynamic_inflation_deflation():
    cfg = BacktestConfig(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 6, 30),
        initial_capital=Decimal("100000.00"),
        use_dynamic_inflation=True,
        accrue_cash_yield=False,
        inflation_annual_rate=0.50,
        benchmark_tickers=[],
    )

    mock_loader = MagicMock()
    # Price constant at 10.00
    mock_loader.get_price.return_value = Decimal("10.00")
    mock_loader.get_tefas_returns.return_value = {}
    mock_loader.get_benchmark_returns.return_value = []

    # Dynamic CPI: 1000 at start (Jan 2024), 1250 at end (June 2024) -> +25% inflation over 6 months
    mock_loader.get_cpi_index.side_effect = lambda d: (
        1000.0 if d == date(2024, 1, 1) else 1250.0
    )

    mock_signal = MagicMock()
    mock_signal.evaluate_all.return_value = []
    mock_alloc = MagicMock()
    mock_alloc.allocate.return_value = []
    mock_app_cfg = MagicMock()

    engine = BacktestEngine(cfg, mock_loader, mock_signal, mock_alloc, mock_app_cfg)
    result = engine.run(["TIE"])

    # Nominal capital stayed at 100k (no trades)
    assert result.final_value == Decimal("100000.00")
    assert result.total_return_pct == 0.0

    # Real capital deflated by 1000 / 1250 = 0.80 -> 80,000 TL real value (-20% real return)
    assert result.real_total_return_pct is not None
    assert round(result.real_total_return_pct, 1) == -20.0
