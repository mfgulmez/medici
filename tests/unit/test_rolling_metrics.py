"""
Unit tests for Faz 2 rolling metrics and advanced analytics in PerformanceMetrics.
"""

import pytest
import numpy as np
from datetime import date
from decimal import Decimal

from src.backtest.metrics import PerformanceMetrics
from src.backtest.models import (
    TradeRecord,
    DailySnapshot,
    BacktestResult,
    BacktestConfig,
)


class TestRollingMetricsAndAnalytics:
    def test_rolling_sharpe(self):
        """Test rolling Sharpe ratio calculation over a 63-day window."""
        # 100 days of random positive returns with low noise
        np.random.seed(42)
        returns = np.random.normal(0.002, 0.005, 100)

        rolling_s = PerformanceMetrics.rolling_sharpe(
            returns, risk_free_rate=0.425, window=63
        )

        assert len(rolling_s) == 100
        # First 62 elements should be 0.0 (incomplete window)
        assert np.all(rolling_s[:62] == 0.0)
        # From day 63 onwards, values should be non-zero
        assert np.all(rolling_s[62:] != 0.0)

    def test_rolling_beta(self):
        """Test rolling Beta calculation relative to benchmark."""
        np.random.seed(42)
        bm_returns = np.random.normal(0.001, 0.01, 100)
        # Strategy returns highly correlated with benchmark (beta ~ 1.5)
        strat_returns = 1.5 * bm_returns + np.random.normal(0.0, 0.002, 100)

        rolling_b = PerformanceMetrics.rolling_beta(
            strat_returns, bm_returns, window=63
        )

        assert len(rolling_b) == 100
        # First 62 elements should be 0.0
        assert np.all(rolling_b[:62] == 0.0)
        # Rolling beta around day 63+ should be close to 1.5
        assert np.mean(rolling_b[62:]) == pytest.approx(1.5, abs=0.25)

    def test_rolling_drawdown(self):
        """Test instantaneous drawdown percentage calculation."""
        # Equity curve going from 100 -> 120 -> 90 -> 110
        equity = np.array([100.0, 110.0, 120.0, 108.0, 90.0, 105.0, 120.0, 130.0])

        dd = PerformanceMetrics.rolling_drawdown(equity)

        assert len(dd) == 8
        assert dd[0] == 0.0  # 100 (peak 100) -> 0%
        assert dd[2] == 0.0  # 120 (peak 120) -> 0%
        assert dd[3] == pytest.approx(-10.0, abs=0.1)  # 108/120 - 1 = -10%
        assert dd[4] == pytest.approx(-25.0, abs=0.1)  # 90/120 - 1 = -25%
        assert dd[6] == 0.0  # Back to peak 120 -> 0%

    def test_return_distribution(self):
        """Test return distribution stats (skewness, kurtosis, percentiles)."""
        np.random.seed(42)
        returns = np.random.normal(0.001, 0.01, 200)

        dist = PerformanceMetrics.return_distribution(returns)

        assert "mean" in dist
        assert "std" in dist
        assert "skewness" in dist
        assert "kurtosis" in dist
        assert "p5" in dist
        assert "p95" in dist
        assert dist["p5"] < dist["mean"] < dist["p95"]

    def test_trade_analytics(self):
        """Test advanced trade analytics with TradeRecord list."""
        trades = [
            TradeRecord(
                trade_date="2025-01-10",
                asset_code="TIE",
                action="BUY",
                quantity=Decimal("100"),
                base_price=Decimal("10.0"),
                execution_price=Decimal("10.0"),
                net_proceeds=Decimal("1000.0"),
            ),
            TradeRecord(
                trade_date="2025-01-20",
                asset_code="TIE",
                action="SELL",
                quantity=Decimal("100"),
                base_price=Decimal("12.0"),
                execution_price=Decimal("12.0"),
                net_proceeds=Decimal("1200.0"),
                pnl=Decimal("200.0"),
            ),
            TradeRecord(
                trade_date="2025-02-01",
                asset_code="TI3",
                action="BUY",
                quantity=Decimal("50"),
                base_price=Decimal("20.0"),
                execution_price=Decimal("20.0"),
                net_proceeds=Decimal("1000.0"),
            ),
            TradeRecord(
                trade_date="2025-02-15",
                asset_code="TI3",
                action="SELL",
                quantity=Decimal("50"),
                base_price=Decimal("18.0"),
                execution_price=Decimal("18.0"),
                net_proceeds=Decimal("900.0"),
                pnl=Decimal("-100.0"),
            ),
        ]

        analytics = PerformanceMetrics.trade_analytics(trades)

        assert analytics["total_trades"] == 4
        assert analytics["best_trade_pnl"] == 200.0
        assert analytics["worst_trade_pnl"] == -100.0
        assert analytics["avg_trade_pnl"] == 50.0
        assert "TIE" in analytics["asset_breakdown"]
        assert "TI3" in analytics["asset_breakdown"]
        assert analytics["asset_breakdown"]["TIE"]["total_pnl"] == 200.0
        assert analytics["asset_breakdown"]["TI3"]["total_pnl"] == -100.0
