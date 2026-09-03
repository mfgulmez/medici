from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.engine import BacktestEngine
from src.backtest.models import (
    BacktestConfig,
    BacktestResult,
    DailySnapshot,
    OptimizationResult,
    StabilityReport,
)
from src.backtest.optimizer import StrategyOptimizer
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


def create_mock_base_engine():
    config = BacktestConfig(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 12, 31),
        initial_capital=Decimal("10000.0"),
    )
    rules = StrategyRules(rsi_oversold=25, dip_buy_atr_multiplier=2.0)
    signal_engine = SignalEngine(rules, storage=MagicMock())
    allocator = PortfolioAllocator()
    data_loader = MagicMock()
    app_config = MagicMock()

    engine = BacktestEngine(config, data_loader, signal_engine, allocator, app_config)

    # Mock run method
    def mock_run(funds):
        # Return different sharpe based on rsi_oversold setting
        sr = engine.signal_engine._strategy_rules
        oversold = sr.rsi_oversold if sr else 25
        sharpe = 2.0 if oversold == 30 else 1.2
        return BacktestResult(
            config=engine.config,
            total_return_pct=10.0,
            sharpe_ratio=sharpe,
            sortino_ratio=sharpe * 1.2,
            calmar_ratio=1.5,
            max_drawdown_pct=5.0,
            total_trades_executed=10,
            final_value=Decimal("11000.0"),
            daily_snapshots=[
                DailySnapshot(
                    date="2025-12-31",
                    total_value=Decimal("11000.0"),
                    cash=Decimal("1000.0"),
                    holdings={},
                    active_signals=0,
                )
            ],
        )

    engine.run = MagicMock(side_effect=mock_run)
    return engine


def test_optimizer_init():
    engine = create_mock_base_engine()
    optimizer = StrategyOptimizer(engine)
    assert optimizer.base_engine == engine


def test_create_engine_with_params():
    engine = create_mock_base_engine()
    optimizer = StrategyOptimizer(engine)

    new_engine = optimizer.create_engine_with_params(
        {"rsi_oversold": 30, "dip_buy_atr_multiplier": 2.5},
        start_date=date(2025, 3, 1),
        end_date=date(2025, 9, 30),
        initial_capital=Decimal("20000.0"),
    )

    assert new_engine.signal_engine._strategy_rules.rsi_oversold == 30
    assert new_engine.signal_engine._strategy_rules.dip_buy_atr_multiplier == 2.5
    assert new_engine.config.start_date == date(2025, 3, 1)
    assert new_engine.config.end_date == date(2025, 9, 30)
    assert new_engine.config.initial_capital == Decimal("20000.0")


def test_grid_search_optimization():
    engine = create_mock_base_engine()
    optimizer = StrategyOptimizer(engine)

    def mock_create_engine(param_dict, **kwargs):
        e = create_mock_base_engine()
        if "rsi_oversold" in param_dict:
            e.signal_engine._strategy_rules.rsi_oversold = param_dict["rsi_oversold"]
        return e

    optimizer.create_engine_with_params = MagicMock(side_effect=mock_create_engine)

    res = optimizer.optimize(
        funds=["TIE"],
        param_grid={"rsi_oversold": [25, 30]},
        method="grid",
        objective="sharpe",
    )

    assert isinstance(res, OptimizationResult)
    assert res.total_combinations_tested == 2
    assert res.best_params == {"rsi_oversold": 30}
    assert res.best_score == 2.0
    assert len(res.all_results) == 2
    assert res.all_results[0]["total_trades"] == 10
    assert len(res.top_candidates) == 2
    assert res.top_candidates[0]["total_trades"] == 10


def test_parameter_stability():
    engine = create_mock_base_engine()
    optimizer = StrategyOptimizer(engine)

    def mock_create_engine(param_dict, **kwargs):
        e = create_mock_base_engine()
        if "rsi_oversold" in param_dict:
            e.signal_engine._rules.rsi_oversold = param_dict["rsi_oversold"]
        return e

    optimizer.create_engine_with_params = MagicMock(side_effect=mock_create_engine)

    param_grid = {"rsi_oversold": [25, 30], "sma_short": [15, 20]}
    stability = optimizer.parameter_stability(
        funds=["TIE"], param_grid=param_grid, objective="sharpe"
    )

    assert isinstance(stability, StabilityReport)
    assert 0.0 <= stability.stability_score <= 1.0
    assert isinstance(stability.is_stable, bool)
    assert "rsi_oversold" in stability.parameter_sensitivity
    assert "sma_short" in stability.parameter_sensitivity


def test_random_search_optimization():
    engine = create_mock_base_engine()
    optimizer = StrategyOptimizer(engine)

    def mock_create_engine(param_dict, **kwargs):
        e = create_mock_base_engine()
        if "rsi_oversold" in param_dict:
            e.signal_engine._rules.rsi_oversold = param_dict["rsi_oversold"]
        return e

    optimizer.create_engine_with_params = MagicMock(side_effect=mock_create_engine)

    # 5x5x5 = 125 combinations, max_evals=5 will sample 5
    res = optimizer.optimize(
        funds=["TIE"],
        param_grid={
            "rsi_oversold": [20, 25, 30, 35, 40],
            "sma_short": [10, 15, 20, 25, 30],
            "sma_long": [50, 60, 70, 80, 90],
        },
        method="random_search",
        objective="sharpe",
        max_evals=5,
        top_n=3,
    )

    assert isinstance(res, OptimizationResult)
    assert res.total_combinations_tested == 5
    assert len(res.all_results) == 5
    assert len(res.top_candidates) == 3
    assert res.p_value is not None
    assert res.stability_score is not None


def test_bayesian_optimization():
    engine = create_mock_base_engine()
    optimizer = StrategyOptimizer(engine)

    def mock_create_engine(param_dict, **kwargs):
        e = create_mock_base_engine()
        return e

    optimizer.create_engine_with_params = MagicMock(side_effect=mock_create_engine)

    res = optimizer.optimize(
        funds=["TIE"],
        param_grid={
            "rsi_oversold": [20, 25, 30],
            "dip_buy_atr_multiplier": [1.5, 2.0],
            "profit_take_atr_multiplier": [2.5, 3.0],
        },
        method="bayesian",
        objective="sharpe",
        max_evals=5,
    )

    assert isinstance(res, OptimizationResult)
    assert res.method == "bayesian"
    assert res.total_combinations_tested == 5
    assert len(res.all_results) == 5
    assert res.all_results[0]["total_trades"] == 10
    assert len(res.top_candidates) == 5
    assert res.top_candidates[0]["total_trades"] == 10

    # Verify all float parameters are discretized to at most 2 decimal places
    for cand in res.all_results:
        params = cand["params"]
        for k in ["dip_buy_atr_multiplier", "profit_take_atr_multiplier"]:
            if k in params:
                val = params[k]
                assert isinstance(val, float)
                # Float representation rounded to 2 decimals should match round(val, 2)
                assert val == round(val, 2)


def test_optimize_request_rate_defaults_and_null_fallbacks():
    from src.backtest.models import BacktestRequest, OptimizeRequest

    # 1. OptimizeRequest with omitted rates
    req1 = OptimizeRequest(
        start_date="2026-01-01",
        end_date="2026-06-01",
        funds_to_trade=["TIE"],
    )
    assert req1.inflation_annual_rate == 0.50
    assert req1.cash_yield_rate is None
    assert req1.risk_free_rate is None
    assert req1.use_dynamic_inflation is True

    # 2. OptimizeRequest with None / empty string rates from forms
    req2 = OptimizeRequest(
        start_date="2026-01-01",
        end_date="2026-06-01",
        funds_to_trade=["TIE"],
        inflation_annual_rate=None,  # type: ignore
        cash_yield_rate="",  # type: ignore
        risk_free_rate=None,  # type: ignore
    )
    assert req2.inflation_annual_rate == 0.50
    assert req2.cash_yield_rate is None
    assert req2.risk_free_rate is None

    # 3. BacktestRequest with None rates
    bt_req = BacktestRequest(
        start_date="2026-01-01",
        end_date="2026-06-01",
        funds_to_trade=["TIE"],
        inflation_annual_rate=None,  # type: ignore
    )
    assert bt_req.inflation_annual_rate == 0.50
