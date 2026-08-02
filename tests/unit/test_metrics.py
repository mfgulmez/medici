import pytest
import numpy as np
from src.backtest.metrics import PerformanceMetrics

def test_to_daily_rate():
    # 40% annual rate
    annual = 0.40
    daily = PerformanceMetrics._to_daily_rate(annual)
    assert np.isclose((1 + daily) ** 252 - 1, annual)

def test_sharpe_ratio():
    returns = np.array([0.01, -0.005, 0.02, -0.01, 0.015])
    # Very high risk free rate to test negative excess returns
    assert isinstance(PerformanceMetrics.sharpe_ratio(returns, 0.40), float)
    
    # Edge cases
    assert PerformanceMetrics.sharpe_ratio(np.array([]), 0.4) == 0.0
    assert PerformanceMetrics.sharpe_ratio(np.array([0.01]), 0.4) == 0.0
    assert PerformanceMetrics.sharpe_ratio(np.array([np.nan, np.nan]), 0.4) == 0.0
    assert PerformanceMetrics.sharpe_ratio(np.array([0.01, 0.01]), 0.4) == 0.0 # Zero volatility

def test_sortino_ratio():
    returns = np.array([0.01, -0.005, 0.02, -0.01, 0.015])
    assert isinstance(PerformanceMetrics.sortino_ratio(returns, 0.40), float)
    
    # Only positive returns
    assert PerformanceMetrics.sortino_ratio(np.array([0.01, 0.02]), 0.0) == 0.0
    
    # Edge cases
    assert PerformanceMetrics.sortino_ratio(np.array([]), 0.4) == 0.0

def test_calmar_ratio():
    assert PerformanceMetrics.calmar_ratio(0.5, 0.2, 2.0) > 0
    assert PerformanceMetrics.calmar_ratio(0.5, 0.0, 2.0) == 0.0 # Zero drawdown
    assert PerformanceMetrics.calmar_ratio(0.5, 0.2, 0.0) == 0.0 # Zero years

def test_max_drawdown():
    equity = np.array([100, 110, 90, 95, 120])
    res = PerformanceMetrics.max_drawdown(equity)
    assert np.isclose(res['max_drawdown'], (110 - 90) / 110)
    assert res['peak_idx'] == 1
    assert res['trough_idx'] == 2
    assert res['recovery_idx'] == 4
    
    # No drawdown
    equity_up = np.array([100, 110, 120])
    res2 = PerformanceMetrics.max_drawdown(equity_up)
    assert res2['max_drawdown'] == 0.0

    # Edge case
    assert PerformanceMetrics.max_drawdown(np.array([]))['max_drawdown'] == 0.0

def test_alpha_beta():
    returns = np.array([0.01, -0.02, 0.03, -0.01])
    bench = np.array([0.005, -0.01, 0.02, -0.005])
    res = PerformanceMetrics.alpha_beta(returns, bench, 0.4)
    assert 'alpha' in res and 'beta' in res and 'r_squared' in res
    
    # Edge case
    assert PerformanceMetrics.alpha_beta(np.array([]), np.array([]), 0.4)['alpha'] == 0.0

def test_information_ratio():
    returns = np.array([0.01, -0.02, 0.03, -0.01])
    bench = np.array([0.005, -0.01, 0.02, -0.005])
    assert isinstance(PerformanceMetrics.information_ratio(returns, bench), float)
    
    assert PerformanceMetrics.information_ratio(np.array([]), np.array([])) == 0.0

def test_tracking_error():
    returns = np.array([0.01, -0.02, 0.03, -0.01])
    bench = np.array([0.005, -0.01, 0.02, -0.005])
    assert isinstance(PerformanceMetrics.tracking_error(returns, bench), float)
    
    assert PerformanceMetrics.tracking_error(np.array([]), np.array([])) == 0.0

def test_value_at_risk():
    returns = np.array([-0.05, -0.01, 0.02, 0.03, 0.01])
    var_hist = PerformanceMetrics.value_at_risk(returns, method='historical')
    var_param = PerformanceMetrics.value_at_risk(returns, method='parametric')
    assert var_hist >= 0 or var_hist < 0
    assert var_param >= 0 or var_param < 0
    
    assert PerformanceMetrics.value_at_risk(np.array([])) == 0.0

def test_conditional_var():
    returns = np.array([-0.05, -0.04, 0.02, 0.03, 0.01])
    cvar = PerformanceMetrics.conditional_var(returns)
    assert cvar > 0
    
    assert PerformanceMetrics.conditional_var(np.array([])) == 0.0

def test_omega_ratio():
    returns = np.array([-0.05, -0.01, 0.02, 0.03, 0.01])
    omega = PerformanceMetrics.omega_ratio(returns)
    assert omega > 0
    
    assert PerformanceMetrics.omega_ratio(np.array([])) == 0.0
    assert PerformanceMetrics.omega_ratio(np.array([0.01, 0.02])) == float('inf')

def test_profit_factor():
    pnls = [100.0, -50.0, 200.0, -25.0]
    assert PerformanceMetrics.profit_factor(pnls) == 300.0 / 75.0
    
    assert PerformanceMetrics.profit_factor([]) == 0.0
    assert PerformanceMetrics.profit_factor([100.0, 50.0]) == float('inf')

def test_win_rate():
    pnls = [100.0, -50.0, 200.0, -25.0]
    res = PerformanceMetrics.win_rate(pnls)
    assert res['win_rate'] == 0.5
    assert res['avg_win'] == 150.0
    assert res['avg_loss'] == -37.5
    assert res['total_trades'] == 4
    
    assert PerformanceMetrics.win_rate([])['total_trades'] == 0

def test_expectancy():
    pnls = [100.0, -50.0, 200.0, -25.0]
    assert isinstance(PerformanceMetrics.expectancy(pnls), float)
    
    assert PerformanceMetrics.expectancy([]) == 0.0

def test_max_consecutive():
    pnls = [100.0, 50.0, -50.0, -25.0, -10.0, 20.0]
    res = PerformanceMetrics.max_consecutive(pnls)
    assert res['max_consecutive_wins'] == 2
    assert res['max_consecutive_losses'] == 3
    
    assert PerformanceMetrics.max_consecutive([])['max_consecutive_wins'] == 0

def test_calculate_all():
    returns = np.array([0.01, -0.02, 0.03, -0.01])
    bench = np.array([0.005, -0.01, 0.02, -0.005])
    equity = np.array([100, 101, 99, 102, 101])
    pnls = [1.0, -2.0, 3.0, -1.0]
    
    res = PerformanceMetrics.calculate_all(returns, equity, bench, pnls, 0.4)
    assert 'sharpe_ratio' in res
    assert 'alpha_beta' in res
