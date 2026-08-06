import pytest
import numpy as np
from decimal import Decimal
from datetime import datetime, timezone
from unittest.mock import MagicMock

from src.backtest.metrics import PerformanceMetrics
from src.portfolio.valuator import PortfolioValuator
from src.core.models import AssetType


def test_var_and_cvar_edge_cases():
    # 1. All NaN returns
    nan_ret = np.array([np.nan, np.nan, np.nan])
    assert PerformanceMetrics.value_at_risk(nan_ret) == 0.0
    assert PerformanceMetrics.conditional_var(nan_ret) == 0.0

    # 2. Parametric VaR with single data point (clean_returns.size == 1)
    single_ret = np.array([0.05])
    var_single = PerformanceMetrics.value_at_risk(single_ret, method="parametric")
    assert var_single == -0.05

    # 3. Unknown method for VaR returns 0.0
    assert (
        PerformanceMetrics.value_at_risk(
            np.array([-0.01, -0.02]), method="unknown_method"
        )
        == 0.0
    )

    # 4. CVaR when tail_returns is empty (e.g. identical positive returns where no return <= -VaR)
    pos_ret = np.array([0.02, 0.02, 0.02, 0.02])
    cvar_pos = PerformanceMetrics.conditional_var(pos_ret)
    assert isinstance(cvar_pos, float)


def test_portfolio_valuator_return_vs_inflation():
    mock_tracker = MagicMock()
    mock_market = MagicMock()
    mock_storage = MagicMock()

    # Create mock summary with 50% return
    mock_summary = MagicMock()
    mock_summary.total_return_pct = 0.50

    valuator = PortfolioValuator(mock_tracker, mock_market, mock_storage)
    valuator._summary_cache = mock_summary
    valuator._summary_cache_ts = 999999999999.0  # future timestamp so cache hits

    # 1. Against 32% inflation -> real return > 0
    res1 = valuator.get_return_vs_inflation(inflation_rate=0.32)
    assert res1["portfolio_return_pct"] == 0.50
    assert res1["inflation_rate"] == 0.32
    assert res1["beating_inflation"] is True
    assert res1["real_return"] > 0

    # 2. Against 60% inflation -> real return < 0
    res2 = valuator.get_return_vs_inflation(inflation_rate=0.60)
    assert res2["beating_inflation"] is False
    assert res2["real_return"] < 0


def test_portfolio_equity_curve_analytics():
    # Simulate a 10-day portfolio equity curve
    equity_curve = np.array(
        [10000, 10100, 10050, 10200, 9900, 10300, 10500, 10400, 10600, 10800],
        dtype=float,
    )

    # Calculate daily returns
    returns = np.diff(equity_curve) / equity_curve[:-1]

    var_95 = PerformanceMetrics.value_at_risk(
        returns, confidence=0.95, method="historical"
    )
    cvar_95 = PerformanceMetrics.conditional_var(returns, confidence=0.95)
    dd = PerformanceMetrics.max_drawdown(equity_curve)
    sharpe = PerformanceMetrics.sharpe_ratio(returns, risk_free_rate=0.40, periods=252)
    sortino = PerformanceMetrics.sortino_ratio(
        returns, risk_free_rate=0.40, periods=252
    )

    assert isinstance(var_95, float)
    assert isinstance(cvar_95, float)
    assert dd["max_drawdown"] >= 0.0
    assert isinstance(sharpe, float)
    assert isinstance(sortino, float)


def test_calculate_all_extreme_cases():
    # All zero returns (zero volatility)
    ret_zero = np.zeros(10)
    bench_zero = np.zeros(10)
    eq_zero = np.ones(10) * 100.0
    pnls_empty = []

    res = PerformanceMetrics.calculate_all(
        ret_zero, eq_zero, bench_zero, pnls_empty, risk_free_rate=0.40
    )
    assert res["sharpe_ratio"] == 0.0
    assert res["sortino_ratio"] <= 0.0
    assert res["drawdown_stats"]["max_drawdown"] == 0.0
    assert res["win_rate_stats"]["total_trades"] == 0
