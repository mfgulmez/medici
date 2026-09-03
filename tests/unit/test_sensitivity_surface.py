from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig, BacktestResult
from src.backtest.sensitivity import SensitivityAnalyzer
from src.core.config import AppConfig
from src.signals.rules import StrategyRules


def test_sensitivity_surface_analysis_and_engine_immutability():
    cfg = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 10),
        initial_capital=Decimal("100000.00"),
    )

    mock_loader = MagicMock()
    mock_signal = MagicMock()
    initial_rules = StrategyRules(rsi_oversold=25, dip_buy_atr_multiplier=2.0)
    mock_signal._strategy_rules = initial_rules

    mock_alloc = MagicMock()
    app_cfg = AppConfig()

    engine = BacktestEngine(cfg, mock_loader, mock_signal, mock_alloc, app_cfg)
    analyzer = SensitivityAnalyzer(engine)

    def fake_create_engine(params):
        mock_fresh = MagicMock()
        res = MagicMock(spec=BacktestResult)
        res.sharpe_ratio = 1.5
        res.total_return_pct = 8.0
        res.max_drawdown_pct = 3.0
        mock_fresh.run.return_value = res
        return mock_fresh

    analyzer._create_engine_with_params = fake_create_engine  # type: ignore

    result = analyzer.analyze_2d(
        funds=["TIE"],
        param1_name="rsi_oversold",
        param1_range=[20, 25],
        param2_name="dip_buy_atr_multiplier",
        param2_range=[1.5, 2.0],
    )

    assert result["total_points_evaluated"] == 4
    assert len(result["sharpe_matrix"]) == 2
    assert len(result["sharpe_matrix"][0]) == 2
    assert "mean_sharpe" in result
    assert "is_stable" in result

    # CRITICAL: Verify base engine's _strategy_rules was NOT mutated
    assert engine.signal_engine._strategy_rules.rsi_oversold == 25
    assert engine.signal_engine._strategy_rules.dip_buy_atr_multiplier == 2.0


def test_sensitivity_create_engine_with_params():
    cfg = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 10),
        initial_capital=Decimal("100000.00"),
    )

    mock_loader = MagicMock()
    mock_signal = MagicMock()
    initial_rules = StrategyRules(rsi_oversold=25, dip_buy_atr_multiplier=2.0)
    mock_signal._strategy_rules = initial_rules
    mock_alloc = MagicMock()
    app_cfg = AppConfig()

    engine = BacktestEngine(cfg, mock_loader, mock_signal, mock_alloc, app_cfg)
    analyzer = SensitivityAnalyzer(engine)

    fresh_engine = analyzer._create_engine_with_params(
        {"rsi_oversold": 18, "dip_buy_atr_multiplier": 3.5}
    )

    assert fresh_engine is not engine
    assert fresh_engine.signal_engine is not engine.signal_engine
    # Base engine unchanged
    assert engine.signal_engine._strategy_rules.rsi_oversold == 25
