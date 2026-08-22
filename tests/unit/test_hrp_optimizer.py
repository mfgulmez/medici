import numpy as np
import pytest

from src.backtest.optimizer import HierarchicalRiskParityOptimizer


@pytest.mark.unit

def test_hrp_weights_sum_to_one():
    # 4 synthetic uncorrelated assets
    np.random.seed(42)
    returns = np.random.normal(0.001, 0.02, size=(250, 4))
    assets = ["A", "B", "C", "D"]

    optimizer = HierarchicalRiskParityOptimizer()
    weights = optimizer.optimize_weights(assets=assets, returns_matrix=returns)

    assert len(weights) == 4
    total_w = sum(weights.values())
    assert pytest.approx(total_w, abs=1e-5) == 1.0
    for w in weights.values():
        assert w >= 0.0


@pytest.mark.unit
def test_capped_hrp_enforces_spk_bounds():
    # 3 assets where asset A has almost 0 volatility (e.g. money market)
    np.random.seed(42)
    ret_a = np.random.normal(0.0001, 0.0001, size=(250, 1))  # Very low variance
    ret_b = np.random.normal(0.001, 0.05, size=(250, 1))    # High variance
    ret_c = np.random.normal(0.001, 0.05, size=(250, 1))    # High variance
    returns = np.hstack([ret_a, ret_b, ret_c])
    assets = ["PPF", "STOCK1", "STOCK2"]

    optimizer = HierarchicalRiskParityOptimizer(max_weight=0.50)
    weights = optimizer.optimize_weights(assets=assets, returns_matrix=returns)

    assert pytest.approx(sum(weights.values()), abs=1e-5) == 1.0
    for sym, w in weights.items():
        assert w <= 0.50001  # Box constraint enforced
