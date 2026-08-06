import os
import pytest
from datetime import date
from decimal import Decimal

from src.backtest.models import (
    BacktestConfig,
    BacktestResult,
    DailySnapshot,
    TradeRecord,
)
from src.backtest.plotter import (
    generate_html_report,
    _compute_monthly_returns,
    _build_kpi_cards_html,
    _build_monthly_table_html,
    _build_trade_log_table_html,
)


def create_sample_result():
    config = BacktestConfig(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 3, 31),
        initial_capital=Decimal("10000.0"),
        risk_free_rate=0.425,
        benchmark_tickers=["TIE", "IPB"],
    )

    snapshots = [
        DailySnapshot(
            date="2025-01-01",
            total_value=Decimal("10000.0"),
            cash=Decimal("10000.0"),
            holdings={},
            active_signals=0,
        ),
        DailySnapshot(
            date="2025-01-31",
            total_value=Decimal("10500.0"),
            cash=Decimal("2000.0"),
            holdings={"TIE": Decimal("100")},
            active_signals=1,
        ),
        DailySnapshot(
            date="2025-02-01",
            total_value=Decimal("10550.0"),
            cash=Decimal("2000.0"),
            holdings={"TIE": Decimal("100")},
            active_signals=1,
        ),
        DailySnapshot(
            date="2025-02-28",
            total_value=Decimal("10300.0"),
            cash=Decimal("2000.0"),
            holdings={"TIE": Decimal("100")},
            active_signals=1,
        ),
        DailySnapshot(
            date="2025-03-01",
            total_value=Decimal("10350.0"),
            cash=Decimal("2000.0"),
            holdings={"TIE": Decimal("100")},
            active_signals=1,
        ),
        DailySnapshot(
            date="2025-03-31",
            total_value=Decimal("11000.0"),
            cash=Decimal("11000.0"),
            holdings={},
            active_signals=0,
        ),
    ]

    trades = [
        TradeRecord(
            asset_code="TIE",
            action="BUY",
            quantity=Decimal("100"),
            execution_price=Decimal("85.00"),
            base_price=Decimal("85.00"),
            commission=Decimal("4.25"),
            stopaj=Decimal("0.0"),
            net_proceeds=Decimal("-8504.25"),
            trade_date="2025-01-15",
            settlement_date="2025-01-15",
            pnl=None,
        ),
        TradeRecord(
            asset_code="TIE",
            action="SELL",
            quantity=Decimal("100"),
            execution_price=Decimal("90.00"),
            base_price=Decimal("90.00"),
            commission=Decimal("4.50"),
            stopaj=Decimal("0.0"),
            net_proceeds=Decimal("8995.50"),
            trade_date="2025-03-25",
            settlement_date="2025-03-27",
            pnl=Decimal("491.25"),
        ),
    ]

    bm_metrics = {
        "TIE": {
            "alpha": 0.05,
            "beta": 0.95,
            "r_squared": 0.88,
            "information_ratio": 0.75,
            "tracking_error": 4.5,
            "benchmark_return_pct": 8.0,
        },
        "IPB": {
            "alpha": 0.02,
            "beta": 0.10,
            "r_squared": 0.15,
            "information_ratio": 0.20,
            "tracking_error": 12.0,
            "benchmark_return_pct": 10.0,
        },
    }

    bm_curves = {
        "TIE": [10000.0, 10200.0, 10250.0, 10100.0, 10150.0, 10800.0],
        "IPB": [10000.0, 10300.0, 10350.0, 10600.0, 10650.0, 11000.0],
    }

    return BacktestResult(
        config=config,
        final_value=Decimal("11000.0"),
        total_return_pct=10.0,
        max_drawdown_pct=2.37,
        sharpe_ratio=1.65,
        sortino_ratio=2.40,
        calmar_ratio=3.50,
        alpha=0.05,
        beta=0.95,
        r_squared=0.88,
        information_ratio=0.75,
        tracking_error=4.5,
        var_95=-1.20,
        cvar_95=-1.80,
        omega_ratio=1.45,
        profit_factor=2.10,
        win_rate=66.67,
        expectancy=245.0,
        max_consecutive_wins=4,
        max_consecutive_losses=1,
        max_drawdown_duration_days=15,
        max_drawdown_recovery_days=10,
        daily_snapshots=snapshots,
        total_trades_executed=2,
        benchmark_metrics=bm_metrics,
        benchmark_curves=bm_curves,
        trade_log=trades,
    )


def test_compute_monthly_returns():
    res = create_sample_result()
    monthly = _compute_monthly_returns(res.daily_snapshots)

    assert 2025 in monthly
    # Jan 2025: start 10000, end 10500 -> +5.0%
    assert abs(monthly[2025][1] - 5.0) < 0.01
    # YTD (month 13): start 10000, end 11000 -> +10.0%
    assert abs(monthly[2025][13] - 10.0) < 0.01


def test_build_kpi_cards_html():
    res = create_sample_result()
    html = _build_kpi_cards_html(res)
    assert "Total Return" in html
    assert "10.00%" in html
    assert "Sharpe Ratio" in html
    assert "1.65" in html


def test_build_monthly_table_html():
    res = create_sample_result()
    monthly = _compute_monthly_returns(res.daily_snapshots)
    html = _build_monthly_table_html(monthly)
    assert "heatmap-table" in html
    assert "+5.0%" in html
    assert "+10.0%" in html


def test_build_trade_log_table_html():
    res = create_sample_result()
    html = _build_trade_log_table_html(res.trade_log)
    assert "trade-table" in html
    assert "TIE" in html
    assert "badge-buy" in html
    assert "badge-sell" in html


def test_generate_html_report(tmp_path):
    res = create_sample_result()
    report_file = os.path.join(tmp_path, "test_advanced_report.html")

    out_path = generate_html_report(res, output_path=report_file)
    assert out_path == report_file
    assert os.path.exists(report_file)

    with open(report_file, "r", encoding="utf-8") as f:
        content = f.read()
        assert "Medici Quant Backtest Dashboard" in content
        assert "Executive Summary & Key Performance Indicators" in content
        assert "Multi-Benchmark Equity Curve Comparison" in content
        assert "Underwater Drawdown Analysis" in content
        assert "Monthly Returns Heatmap & Seasonality" in content
        assert "Detailed Trade Execution Log" in content
        assert "Plotly.newPlot" in content  # Interactive plotly chart script embedded
