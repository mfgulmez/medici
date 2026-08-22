from decimal import Decimal

from src.backtest.metrics import PerformanceMetrics
from src.backtest.models import TradeRecord


def test_performance_attribution_math():
    """Verify performance_attribution correctly separates trading return from cash yield."""
    initial_capital = 100000.0
    final_value = 323401.18
    total_cash_interest = 174256.95

    trades = [
        TradeRecord(
            asset_code="GLD",
            action="SELL",
            quantity=Decimal("1.0"),
            execution_price=Decimal("2000.0"),
            base_price=Decimal("2000.0"),
            slippage=Decimal("0"),
            commission=Decimal("5.0"),
            stopaj=Decimal("20.0"),
            net_proceeds=Decimal("1975.0"),
            trade_date="2024-01-01",
            pnl=Decimal("475.0"),
        )
    ]

    attr = PerformanceMetrics.performance_attribution(
        initial_capital=initial_capital,
        final_value=final_value,
        trades=trades,
        daily_snapshots=[],
        total_cash_interest=total_cash_interest,
    )

    assert "pure_trading_return_pct" in attr
    assert "cash_yield_return_pct" in attr
    assert "tax_drag_pct" in attr

    # Cash yield return: 174256.95 / 100000 * 100 = 174.26%
    assert abs(attr["cash_yield_return_pct"] - 174.25695) < 0.01

    # Pure trading return: (323401.18 - 100000 - 174256.95) / 100000 * 100 = 49.14%
    assert abs(attr["pure_trading_return_pct"] - 49.14423) < 0.01

    # Total Stopaj paid
    assert attr["total_stopaj_paid"] == 20.0
