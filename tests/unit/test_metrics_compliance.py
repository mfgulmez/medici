"""
Unit tests verifying mathematical correctness and industry standard compliance
for PerformanceMetrics, BacktestEngine, and Plotter report functions.
"""

from decimal import Decimal

import numpy as np
import pytest

from src.backtest.metrics import PerformanceMetrics
from src.backtest.models import (
    BacktestConfig,
    BacktestResult,
    DailySnapshot,
)
from src.backtest.plotter import _build_kpi_cards_html, _compute_monthly_returns


class TestMetricsCompliance:
    def test_sortino_ratio_downside_deviation_includes_all_n(self):
        """
        Verify Sortino Ratio downside deviation includes all observations (setting positive to 0)
        rather than dividing by count of negative returns only.
        """
        # 10 returns: 5 positive (+0.02), 5 negative (-0.01)
        returns = np.array(
            [0.02, 0.02, 0.02, 0.02, 0.02, -0.01, -0.01, -0.01, -0.01, -0.01]
        )
        rfr = 0.0

        # Manual MAR downside deviation calculation:
        # downside = min(0, r) -> 5 zeros, 5 -0.01 values
        # mean(downside^2) = (5*0 + 5*(0.0001)) / 10 = 0.00005
        # downside_std = sqrt(0.00005) = 0.007071
        sortino = PerformanceMetrics.sortino_ratio(
            returns, risk_free_rate=rfr, periods=252
        )

        expected_mean_excess = np.mean(returns)  # 0.005
        expected_downside_std = np.sqrt(0.00005)
        expected_sortino = (expected_mean_excess / expected_downside_std) * np.sqrt(252)

        assert sortino == pytest.approx(expected_sortino, rel=1e-4)

    def test_calmar_ratio_no_double_annualization(self):
        """
        Verify Calmar Ratio annualizes total return correctly over multi-year periods.
        """
        total_return = 0.44  # 44% total return over 2 years (nominal CAGR = 20%)
        max_dd = 0.10  # 10% drawdown
        years = 2.0

        calmar = PerformanceMetrics.calmar_ratio(total_return, max_dd, years)
        expected_ann_return = (1.44**0.5) - 1.0  # 20%
        expected_calmar = expected_ann_return / max_dd  # 2.0

        assert calmar == pytest.approx(expected_calmar, rel=1e-4)

    def test_alpha_beta_annualization(self):
        """
        Verify Alpha is annualized by multiplying daily alpha by periods (252).
        """
        np.random.seed(42)
        bench = np.random.normal(0.001, 0.01, 252)
        # Strategy has exact +0.0005 daily alpha over benchmark with beta = 1.0
        returns = bench + 0.0005

        ab = PerformanceMetrics.alpha_beta(
            returns, bench, risk_free_rate=0.0, periods=252
        )

        # Expected annual alpha = 0.0005 * 252 = 0.126 (12.6%)
        assert ab["alpha"] == pytest.approx(0.126, abs=0.01)
        assert ab["beta"] == pytest.approx(1.0, abs=0.05)

    def test_max_drawdown_recovery_days(self):
        """
        Verify max_drawdown returns explicit recovery_days key.
        """
        equity = np.array([100.0, 120.0, 90.0, 100.0, 120.0, 130.0])
        res = PerformanceMetrics.max_drawdown(equity)

        assert res["peak_idx"] == 1
        assert res["trough_idx"] == 2
        assert res["recovery_idx"] == 4
        assert res["duration_days"] == 3  # 4 - 1
        assert res["recovery_days"] == 2  # 4 - 2

    def test_monthly_returns_heatmap_captures_day_1(self):
        """
        Verify _compute_monthly_returns includes day 1 return relative to previous month closing.
        """
        snapshots = [
            DailySnapshot(
                date="2025-01-31",
                total_value=Decimal("100.0"),
                cash=Decimal("100.0"),
                holdings={},
                active_signals=0,
            ),
            DailySnapshot(
                date="2025-02-01",
                total_value=Decimal("110.0"),
                cash=Decimal("110.0"),
                holdings={},
                active_signals=0,
            ),
            DailySnapshot(
                date="2025-02-28",
                total_value=Decimal("120.0"),
                cash=Decimal("120.0"),
                holdings={},
                active_signals=0,
            ),
        ]

        monthly = _compute_monthly_returns(snapshots)

        # Jan 2025 return: 100 to 100 -> 0%
        assert monthly[2025][1] == pytest.approx(0.0)
        # Feb 2025 return: should measure from Jan 31 close (100) to Feb 28 close (120) -> +20%
        assert monthly[2025][2] == pytest.approx(20.0)

    def test_kpi_cards_percentage_scaling(self):
        """
        Verify KPI dashboard cards format decimal fractions as proper percentage strings.
        """
        res = BacktestResult(
            config=BacktestConfig(start_date="2025-01-01", end_date="2025-12-31"),
            final_value=Decimal("120000.0"),
            total_return_pct=20.0,
            cagr=0.20,
            real_total_return_pct=10.0,
            real_cagr=0.10,
            max_drawdown_pct=5.0,
            sharpe_ratio=1.5,
            daily_snapshots=[],
            total_trades_executed=10,
            var_95=0.025,  # 2.5%
            cvar_95=0.035,  # 3.5%
            tracking_error=0.15,  # 15%
            win_rate=0.60,  # 60%
            alpha=0.125,  # 12.5%
        )

        html = _build_kpi_cards_html(res)

        assert "2.50%" in html
        assert "3.50%" in html
        assert "15.00%" in html
        assert "60.00%" in html
        assert "12.50%" in html
        assert "Real Return (Infl. Adj.)" in html
        assert "Real CAGR" in html
