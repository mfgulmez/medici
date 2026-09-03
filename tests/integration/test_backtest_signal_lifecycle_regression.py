from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BENCHMARK_FUNDS, BacktestConfig
from src.backtest.simulator import MockStorage
from src.core.config import AppConfig
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


def test_multi_year_backtest_no_flatline_regression() -> None:
    """
    Regression Test (Ticket 04 / ADR 0013):
    Verify that a 3.5-year multi-asset backtest (2023-01-01 to 2026-08-21)
    does not deadlock / flatline in 2024, but instead generates continuous trades
    through August 2026 with dynamic drawdown and active portfolio rebalancing.
    """
    funds = [
        "BIST:AKBNK",
        "BIST:ALARK",
        "BIST:ARCLK",
        "BIST:ASELS",
        "BIST:BIMAS",
        "BIST:EKGYO",
        "BIST:ENKAI",
        "BIST:EREGL",
        "BIST:FROTO",
        "BIST:GARAN",
        "BIST:GUBRF",
        "BIST:HEKTS",
        "BIST:ISCTR",
        "BIST:KCHOL",
        "BIST:KONTR",
        "BIST:KRDMD",
        "BIST:ODAS",
        "BIST:OYAKC",
        "BIST:PETKM",
        "BIST:PGSUS",
        "BIST:SAHOL",
        "BIST:SASA",
        "BIST:SISE",
        "BIST:TCELL",
        "BIST:THYAO",
        "BIST:TOASO",
        "BIST:TUPRS",
        "BIST:YKBNK",
    ]

    cfg = BacktestConfig(
        start_date=date(2023, 1, 1),
        end_date=date(2026, 8, 21),
        initial_capital=Decimal("100000.0"),
        risk_free_rate=0.425,
        benchmark_tickers=list(BENCHMARK_FUNDS.keys()),
        simulate_valor=True,
        simulate_stopaj=True,
        enable_risk_manager=True,
        max_asset_weight=0.15,
    )

    loader = HistoricalDataLoader(
        tefas=MagicMock(), gold=MagicMock(), tcmb=MagicMock(), bist=MagicMock()
    )
    all_funds = list(set(funds + [f"TEFAS:{bm}" for bm in BENCHMARK_FUNDS.keys()]))
    loader.load_data(date(2022, 11, 1), date(2026, 8, 21), all_funds)

    mock_storage = MockStorage()
    bt_rules = StrategyRules(
        dip_buy_atr_multiplier=2.0,
        profit_take_atr_multiplier=3.0,
        rsi_oversold=30,
    )
    signal_engine = SignalEngine(
        rules=bt_rules.get_rules(),
        storage=mock_storage,
        cooldown_days=5,
        signal_ttl_days=5,
    )
    allocator = PortfolioAllocator()
    app_config = AppConfig()

    engine = BacktestEngine(
        config=cfg,
        data_loader=loader,
        signal_engine=signal_engine,
        allocator=allocator,
        app_config=app_config,
    )

    result = engine.run(funds)

    # 1. Continuous trade execution into Q3 2026
    assert len(result.trade_log) >= 100, (
        f"Expected >= 100 trades, got {len(result.trade_log)}"
    )
    last_trade = result.trade_log[-1]
    assert last_trade.trade_date >= "2026-07-01", (
        f"Expected last trade in Q3 2026, but got {last_trade.trade_date}"
    )

    # 2. Trades occurred across every calendar year
    trade_years = {t.trade_date[:4] for t in result.trade_log}
    assert {"2023", "2024", "2025", "2026"}.issubset(trade_years)

    # 3. Portfolio value is dynamic and not flatlined
    daily_values = [float(s.total_value) for s in result.daily_snapshots]
    assert len(daily_values) > 800
    # Confirm maximum consecutive identical value days is < 30 business days
    max_consecutive_flat = 0
    current_consecutive_flat = 0
    for i in range(1, len(daily_values)):
        if abs(daily_values[i] - daily_values[i - 1]) < 0.01:
            current_consecutive_flat += 1
            if current_consecutive_flat > max_consecutive_flat:
                max_consecutive_flat = current_consecutive_flat
        else:
            current_consecutive_flat = 0

    # Confirm maximum consecutive identical value days is < 60 days (preventing multi-month deadlocks)
    assert max_consecutive_flat < 60, (
        f"Found {max_consecutive_flat} consecutive identical portfolio value days (flatline anomaly)"
    )

    # 4. Max drawdown is dynamic and non-zero
    assert result.max_drawdown_pct > 2.0
