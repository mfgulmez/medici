from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig, BacktestRequest
from src.backtest.optimizer import StrategyOptimizer
from src.core.config import AppConfig
from src.portfolio.allocator import PortfolioAllocator
from src.services.backtest import BacktestService
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


def test_optimizer_to_backtest_parameter_parity_and_execution():
    """
    Verify that Candidate #2 parameters from optimization study
    are faithfully translated through BacktestService with 100% execution
    and configuration parity.
    """
    candidate_2_params = {
        "rsi_oversold": 24,
        "dip_buy_atr_multiplier": 2.453912383151806,
        "profit_take_atr_multiplier": 2.766051717369862,
        "sma_short": 31,
        "sma_long": 173,
        "profit_take_ratio": 0.6133374531341964,
        "cooldown_days": 8,
        "trailing_stop_atr_multiplier": 1.897807555097684,
    }

    start_date = date(2024, 1, 1)
    end_date = date(2024, 6, 1)
    funds = ["AKBNK", "EREGL"]

    app_config = AppConfig()

    # 1. Mock Data Loader with consistent synthetic prices
    mock_market_service = MagicMock()
    loader = HistoricalDataLoader(
        tefas=mock_market_service.tefas,
        gold=mock_market_service.gold,
        tcmb=mock_market_service.tcmb,
        bist=mock_market_service.bist,
        cache_dir="data/cache",
    )

    # Populate synthetic prices for test range
    curr = start_date
    import datetime

    while curr <= end_date:
        d_str = curr.strftime("%Y-%m-%d")
        loader.price_history[d_str] = {
            "AKBNK": Decimal("40.0") + Decimal(str((curr.day % 10) * 0.5)),
            "EREGL": Decimal("50.0") - Decimal(str((curr.day % 5) * 0.4)),
            "USD": Decimal("32.0"),
        }
        curr += datetime.timedelta(days=1)

    loader._forward_fill(start_date, end_date, funds + ["USD"])

    base_config = BacktestConfig(
        start_date=start_date,
        end_date=end_date,
        initial_capital=Decimal("100000.0"),
        accrue_cash_yield=False,
    )
    base_engine = BacktestEngine(
        config=base_config,
        data_loader=loader,
        signal_engine=SignalEngine(rules=StrategyRules(), storage=MagicMock()),
        allocator=PortfolioAllocator(),
        app_config=app_config,
    )

    optimizer = StrategyOptimizer(base_engine=base_engine)
    opt_engine = optimizer.create_engine_with_params(candidate_2_params)

    # 2. Run through BacktestService
    service = BacktestService(config=app_config, market_service=mock_market_service)

    req = BacktestRequest(
        start_date="2024-01-01",
        end_date="2024-06-01",
        funds_to_trade=funds,
        initial_capital=100000.0,
        enable_trend_filter=True,
        sma_short=31,
        sma_long=173,
        rsi_oversold=24,
        dip_buy_atr_multiplier=2.453912383151806,
        profit_take_atr_multiplier=2.766051717369862,
        profit_take_ratio=0.6133374531341964,
        enable_trailing_stop=True,
        trailing_stop_atr_multiplier=1.897807555097684,
        cooldown_days=8,
        source_optimization_id="opt_20260823_213802",
        accrue_cash_yield=False,
    )

    # Inspect resolved parameters in opt_engine rules vs service rules
    opt_rules = getattr(opt_engine.signal_engine, "_strategy_rules", None)
    assert opt_rules is not None
    assert opt_rules.sma_short == 31
    assert opt_rules.sma_long == 173
    assert opt_rules.cooldown_days == 8
    assert opt_rules.profit_take_ratio == 0.6133374531341964

    # Run optimizer engine
    opt_res = opt_engine.run(funds)

    # Mock DataLoader inside service to use our pre-filled loader
    orig_load_data = HistoricalDataLoader.load_data
    try:
        HistoricalDataLoader.load_data = lambda self, s, e, f: None
        loader_instance_ref = []

        orig_init = HistoricalDataLoader.__init__

        def custom_init(self, *args, **kwargs):
            orig_init(self, *args, **kwargs)
            self.price_history = loader.price_history
            loader_instance_ref.append(self)

        HistoricalDataLoader.__init__ = custom_init

        service_res_dict = service.run_backtest(req)
    finally:
        HistoricalDataLoader.load_data = orig_load_data
        HistoricalDataLoader.__init__ = orig_init

    # 3. Assert Execution Parity
    assert service_res_dict["total_trades"] == opt_res.total_trades_executed
    assert abs(service_res_dict["return_pct"] - opt_res.total_return_pct) < 1e-4
    assert abs(service_res_dict["max_dd_pct"] - opt_res.max_drawdown_pct) < 1e-4
    assert abs(service_res_dict["sharpe_ratio"] - opt_res.sharpe_ratio) < 1e-4
