import time
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.backtest.simulator import MockStorage
from src.backtest.walk_forward import WalkForwardAnalyzer
from src.core.config import AppConfig
from src.core.models import PricePoint
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


def create_synthetic_data_loader(
    funds: list[str], start_date: date, end_date: date
) -> HistoricalDataLoader:
    loader = MagicMock(spec=HistoricalDataLoader)
    loader.simulation_end_date = None

    # Generate synthetic price history with realistic trend & volatility
    price_map: dict[tuple[str, date], Decimal] = {}
    history_map: dict[str, list[PricePoint]] = {f: [] for f in funds}

    curr = start_date
    base_price = Decimal("100.0")

    # 250 trading bars
    day_idx = 0
    while curr <= end_date:
        for f in funds:
            # Sinusoidal price with upward drift
            drift = Decimal(str(1.0 + (day_idx * 0.001)))
            wave = Decimal(str(1.0 + 0.05 * (day_idx % 20 - 10) / 10.0))
            p = (base_price * drift * wave).quantize(Decimal("0.0001"))
            price_map[(f, curr)] = p
            history_map[f].append(
                PricePoint(
                    date=curr,
                    price=p,
                    high=p * Decimal("1.01"),
                    low=p * Decimal("0.99"),
                    volume=100000,
                )
            )
        curr += timedelta(days=1)
        day_idx += 1

    loader.get_price.side_effect = lambda asset, dt: price_map.get((asset, dt))
    loader.get_adjusted_price.side_effect = lambda asset, dt, **kwargs: price_map.get(
        (asset, dt)
    )
    loader.get_policy_rate.return_value = 0.45
    loader.policy_rate_history = []

    def get_history_window(asset: str, as_of: date, limit: int = 30):
        all_pts = [pt for pt in history_map.get(asset, []) if pt.date <= as_of]
        return all_pts[-limit:]

    loader.get_price_history_window.side_effect = get_history_window
    return loader


@pytest.mark.performance
def test_walk_forward_execution_speed_and_numerical_integrity():
    start_d = date(2024, 1, 1)
    end_d = date(2024, 8, 31)
    funds = ["TIE"]

    loader = create_synthetic_data_loader(funds, start_d - timedelta(days=60), end_d)

    app_cfg = AppConfig()
    rules = StrategyRules()
    sig_engine = SignalEngine(
        rules=rules, cooldown_days=rules.cooldown_days, storage=MockStorage()
    )
    allocator = PortfolioAllocator()
    cfg = BacktestConfig(
        start_date=start_d,
        end_date=end_d,
        initial_capital=Decimal("100000.0"),
    )
    engine = BacktestEngine(
        config=cfg,
        data_loader=loader,
        signal_engine=sig_engine,
        allocator=allocator,
        app_config=app_cfg,
    )

    analyzer = WalkForwardAnalyzer(engine=engine, preset="turkey_standard")
    param_grid = {
        "rsi_oversold": [20, 25, 30],
        "dip_buy_atr_multiplier": [1.5, 2.0, 2.5],
    }

    t0 = time.perf_counter()
    result = analyzer.run(funds=funds, param_grid=param_grid)
    duration = time.perf_counter() - t0

    assert len(result.windows) > 0
    assert result.wfe >= 0.0
    assert isinstance(result.is_robust, bool)
    # Execution under CI with coverage tracing overhead should remain under 30s (sub-5s uninstrumented)
    assert duration < 30.0, f"Walk-forward optimization took too long: {duration:.2f}s"
