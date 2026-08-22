from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.models import OptimizationRequest
from src.backtest.optimizer import StrategyOptimizer


@pytest.mark.unit

def test_strategy_optimizer_hrp_dispatch(monkeypatch):
    loader = MagicMock()
    loader.get_price.return_value = Decimal("100.0")

    # Mock optimize_weights to return balanced weights
    monkeypatch.setattr(
        "src.backtest.optimizer.HierarchicalRiskParityOptimizer.optimize_weights",
        lambda self, assets, returns_matrix: {a: 1.0 / len(assets) for a in assets},
    )

    optimizer = StrategyOptimizer(data_loader=loader)
    req = OptimizationRequest(
        funds_to_trade=["MAC", "TCD", "TIE"],
        start_date=date(2025, 1, 1),
        end_date=date(2025, 6, 1),
        optimization_type="portfolio_weights",
    )

    study = optimizer.optimize_portfolio_weights(req)
    assert study is not None
    assert study.optimal_weights is not None
    assert len(study.optimal_weights) == 3
    assert pytest.approx(sum(study.optimal_weights.values()), abs=1e-5) == 1.0
