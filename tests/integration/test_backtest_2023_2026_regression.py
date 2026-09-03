from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.core.config import AppConfig
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


def test_backtest_split_and_settlement_regression():
    """Verify that BacktestEngine runs end-to-end with zero negative inventories and bounded settlements."""
    start_date = date(2025, 1, 10)
    end_date = date(2025, 1, 30)

    # 1. Setup mock data loader with TI3 prices spanning the 10,000:1 split on 2025-01-20
    tefas_mock = MagicMock()
    gold_mock = MagicMock()
    tcmb_mock = MagicMock()
    bist_mock = MagicMock()

    data_loader = HistoricalDataLoader(
        tefas=tefas_mock,
        gold=gold_mock,
        tcmb=tcmb_mock,
        bist=bist_mock,
        cache_dir="data/cache",
    )

    # Populate price history for TI3 (split on 2025-01-20)
    data_loader.price_history = {
        "2025-01-10": {"TI3": Decimal("1071.18"), "USD": Decimal("35.40")},
        "2025-01-13": {"TI3": Decimal("1069.30"), "USD": Decimal("35.42")},
        "2025-01-14": {"TI3": Decimal("1057.22"), "USD": Decimal("35.45")},
        "2025-01-15": {"TI3": Decimal("1053.94"), "USD": Decimal("35.48")},
        "2025-01-16": {"TI3": Decimal("1056.76"), "USD": Decimal("35.50")},
        "2025-01-17": {"TI3": Decimal("1070.33"), "USD": Decimal("35.52")},
        # 2025-01-20 split 10,000:1
        "2025-01-20": {"TI3": Decimal("0.10885"), "USD": Decimal("35.55")},
        "2025-01-21": {"TI3": Decimal("0.10944"), "USD": Decimal("35.58")},
        "2025-01-22": {"TI3": Decimal("0.10920"), "USD": Decimal("35.60")},
        "2025-01-23": {"TI3": Decimal("0.11012"), "USD": Decimal("35.62")},
        "2025-01-24": {"TI3": Decimal("0.10934"), "USD": Decimal("35.65")},
        "2025-01-27": {"TI3": Decimal("0.10970"), "USD": Decimal("35.68")},
        "2025-01-28": {"TI3": Decimal("0.10823"), "USD": Decimal("35.70")},
        "2025-01-29": {"TI3": Decimal("0.10977"), "USD": Decimal("35.72")},
        "2025-01-30": {"TI3": Decimal("0.10841"), "USD": Decimal("35.75")},
    }
    data_loader._forward_fill(start_date, end_date, ["TI3", "USD"])

    config = BacktestConfig(
        start_date=start_date,
        end_date=end_date,
        initial_capital=Decimal("100000.0"),
        initial_holdings={
            "TI3": Decimal("10.0")
        },  # Holding 10 shares @ ~1070 TL = 10,700 TL
        accrue_cash_yield=False,
    )

    rules = StrategyRules()
    signal_engine = SignalEngine(rules=rules, storage=MagicMock())
    allocator = PortfolioAllocator()
    app_config = AppConfig()

    engine = BacktestEngine(
        config=config,
        data_loader=data_loader,
        signal_engine=signal_engine,
        allocator=allocator,
        app_config=app_config,
    )

    result = engine.run(["TI3", "USD"])

    # 1. Verify result structure and attribution
    assert result.pure_trading_return_pct is not None
    assert result.cash_yield_return_pct == 0.0  # Since accrue_cash_yield is False
    assert result.final_value > Decimal("0")

    # 2. Verify NO holding in any daily snapshot is negative (Zero Oversold Guarantee)
    for snap in result.daily_snapshots:
        for asset, qty in snap.holdings.items():
            assert qty >= Decimal("0"), (
                f"Holding {asset} went negative ({qty}) on {snap.date}"
            )

    # 3. Verify settlement dates are bounded within T+5 business days
    for trade in result.trade_log:
        if trade.settlement_date and trade.trade_date:
            t_dt = date.fromisoformat(trade.trade_date)
            s_dt = date.fromisoformat(trade.settlement_date)
            assert s_dt >= t_dt, f"Settlement before trade date: {trade}"
            assert (s_dt - t_dt).days <= 10, f"Settlement overflow detected: {trade}"
