from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestConfig, BacktestResult, DailySnapshot
from src.backtest.walk_forward import WalkForwardAnalyzer


def test_walk_forward_initialization_presets():
    engine = MagicMock()
    engine.config = BacktestConfig(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 12, 31),
    )

    analyzer = WalkForwardAnalyzer(engine, preset="turkey_standard")
    assert analyzer.train_months == 4
    assert analyzer.test_months == 1

    analyzer_agg = WalkForwardAnalyzer(engine, preset="turkey_aggressive")
    assert analyzer_agg.train_months == 3
    assert analyzer_agg.test_months == 1


def test_walk_forward_run_simulation():
    # Setup mock engine
    cfg = BacktestConfig(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 8, 1),
        initial_capital=Decimal("100000.00"),
    )
    mock_engine = MagicMock()
    mock_engine.config = cfg

    # Setup mock optimizer
    mock_optimizer = MagicMock()

    mock_res = MagicMock(spec=BacktestResult)
    mock_res.final_value = Decimal("105000.00")
    mock_res.holdings = {}
    mock_res.total_return_pct = 5.0
    mock_res.sharpe_ratio = 1.8
    mock_res.max_drawdown_pct = 4.0
    mock_res.total_trades_executed = 10
    mock_res.daily_snapshots = [
        DailySnapshot(
            date="2024-05-01",
            total_value=Decimal("105000.00"),
            cash=Decimal("5000.00"),
            holdings={},
            active_signals=0,
        )
    ]

    mock_opt_result = MagicMock()
    mock_opt_result.best_params = {"rsi_oversold": 25, "dip_buy_atr_multiplier": 2.0}
    mock_opt_result.best_score = 1.8
    mock_opt_result.all_results = [{"return_pct": 10.0, "sharpe": 1.8}]
    mock_optimizer.optimize.return_value = mock_opt_result
    mock_optimizer.clone.return_value.optimize.return_value = mock_opt_result
    mock_optimizer.create_engine_with_params.return_value.run.return_value = mock_res

    analyzer = WalkForwardAnalyzer(
        engine=mock_engine,
        optimizer=mock_optimizer,
        train_months=3,
        test_months=1,
    )

    wf_result = analyzer.run(funds=["TIE"], param_grid={"rsi_oversold": [25]})

    assert wf_result is not None
    assert len(wf_result.windows) > 0
    assert wf_result.wfe >= 0.0
    assert isinstance(wf_result.is_robust, bool)
