import datetime
from datetime import date
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.backtest.optimizer import StrategyOptimizer
from src.core.config import AppConfig
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


@pytest.fixture
def mock_engine() -> BacktestEngine:
    start_date = date(2024, 1, 1)
    end_date = date(2024, 6, 1)
    app_config = AppConfig()

    mock_market_service = MagicMock()
    loader = HistoricalDataLoader(
        tefas=mock_market_service.tefas,
        gold=mock_market_service.gold,
        tcmb=mock_market_service.tcmb,
        bist=mock_market_service.bist,
        cache_dir="data/cache",
    )

    curr = start_date
    while curr <= end_date:
        d_str = curr.strftime("%Y-%m-%d")
        loader.price_history[d_str] = {
            "AKBNK": Decimal("40.0") + Decimal(str((curr.day % 10) * 0.5)),
            "EREGL": Decimal("50.0") - Decimal(str((curr.day % 5) * 0.4)),
            "USD": Decimal("32.0"),
        }
        curr += datetime.timedelta(days=1)

    from src.backtest.simulator import MockStorage

    config = BacktestConfig(
        start_date=start_date,
        end_date=end_date,
        initial_capital=Decimal("100000"),
        risk_free_rate=0.45,
    )
    rules = StrategyRules()
    signal_engine = SignalEngine(rules=rules, storage=MockStorage())
    allocator = PortfolioAllocator()

    return BacktestEngine(
        config=config,
        data_loader=loader,
        signal_engine=signal_engine,
        allocator=allocator,
        app_config=app_config,
    )


@pytest.mark.integration
def test_grid_optimization_statistical_fields(mock_engine: BacktestEngine) -> None:
    """Verify that grid search populates DSR, PSR, plateau breadth, and cliff risk."""
    optimizer = StrategyOptimizer(mock_engine)
    funds = ["AKBNK", "EREGL"]
    param_grid: dict[str, list[Any]] = {
        "rsi_oversold": [25, 30],
        "dip_buy_atr_multiplier": [1.5, 2.0],
    }

    res = optimizer.optimize(
        funds=funds,
        param_grid=param_grid,
        method="grid",
        objective="pure_alpha",
        top_n=2,
    )

    assert res.total_combinations_tested == 4
    assert res.deflated_sharpe_ratio is not None
    assert 0.0 <= res.deflated_sharpe_ratio <= 1.0
    assert res.dsr_p_value is not None
    assert 0.0 <= res.dsr_p_value <= 1.0
    assert res.plateau_breadth is not None
    assert 0.0 <= res.plateau_breadth <= 1.0
    assert res.cliff_risk is not None
    assert 0.0 <= res.cliff_risk <= 1.0

    # Top candidates must have candidate-level PSR
    assert len(res.top_candidates) > 0
    for cand in res.top_candidates:
        assert "probabilistic_sharpe_ratio" in cand
        if cand.get("probabilistic_sharpe_ratio") is not None:
            assert 0.0 <= cand["probabilistic_sharpe_ratio"] <= 1.0


@pytest.mark.integration
def test_bayesian_optimization_statistical_fields(mock_engine: BacktestEngine) -> None:
    """Verify that Bayesian optimization populates DSR, PSR, plateau breadth, and cliff risk."""
    optimizer = StrategyOptimizer(mock_engine)
    funds = ["AKBNK", "EREGL"]
    param_grid: dict[str, list[Any]] = {
        "rsi_oversold": [20, 25, 30, 35],
        "dip_buy_atr_multiplier": [1.5, 2.0, 2.5, 3.0],
        "cooldown_days": [1, 3, 5],
    }

    res = optimizer.optimize(
        funds=funds,
        param_grid=param_grid,
        method="bayesian",
        objective="pure_alpha",
        max_evals=6,
        top_n=3,
    )

    assert res.total_combinations_tested == 6
    assert res.deflated_sharpe_ratio is not None
    assert 0.0 <= res.deflated_sharpe_ratio <= 1.0
    assert res.dsr_p_value is not None
    assert 0.0 <= res.dsr_p_value <= 1.0
    assert res.plateau_breadth is not None
    assert 0.0 <= res.plateau_breadth <= 1.0
    assert res.cliff_risk is not None
    assert 0.0 <= res.cliff_risk <= 1.0

    assert len(res.top_candidates) > 0
    for cand in res.top_candidates:
        assert "probabilistic_sharpe_ratio" in cand
