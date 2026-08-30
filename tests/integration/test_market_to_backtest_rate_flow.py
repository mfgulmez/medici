from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.models import BacktestRequest, BacktestResult, OptimizeRequest
from src.core.config import AppConfig
from src.services.backtest import BacktestService


@pytest.fixture
def sample_market_service():
    service = MagicMock()
    service.get_policy_rate.return_value = Decimal("50.0")
    service.tefas = MagicMock()
    service.gold = MagicMock()
    service.tcmb = MagicMock()
    service.bist = MagicMock()
    return service


def test_market_service_live_policy_rate_propagation_in_backtest(
    sample_market_service, monkeypatch
):
    """
    Assert that when BacktestRequest has risk_free_rate=None, BacktestService queries
    market_service.get_policy_rate() and passes the normalized 0.50 rate into BacktestConfig.
    """
    config = AppConfig()
    service = BacktestService(config=config, market_service=sample_market_service)

    saved_result_holder: list[BacktestResult] = []

    def mock_run(self, funds):
        return BacktestResult(
            config=self.config,
            final_value=Decimal("125000.0"),
            total_return_pct=25.0,
            max_drawdown_pct=5.0,
            sharpe_ratio=1.45,
            sortino_ratio=2.10,
            total_trades_executed=8,
            daily_snapshots=[],
        )

    monkeypatch.setattr("src.backtest.engine.BacktestEngine.run", mock_run)
    monkeypatch.setattr(
        "src.backtest.data_loader.HistoricalDataLoader.load_data",
        lambda self, s, e, f: None,
    )
    monkeypatch.setattr(
        "src.backtest.result_store.BacktestResultStore.save",
        lambda self, res, label=None: saved_result_holder.append(res) or "bt_mock_id",
    )

    req = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=None,
    )

    res = service.run_backtest(req)
    assert res is not None
    assert len(saved_result_holder) == 1
    assert saved_result_holder[0].config.risk_free_rate == 0.50
    assert saved_result_holder[0].config.cash_yield_annual_rate == 0.50
    sample_market_service.get_policy_rate.assert_called()


def test_market_service_live_policy_rate_propagation_in_optimization(
    sample_market_service, monkeypatch
):
    """
    Assert that when OptimizeRequest has risk_free_rate=None, BacktestService queries
    market_service.get_policy_rate() and passes the normalized 0.50 rate into the BacktestEngine config.
    """
    config = AppConfig()
    service = BacktestService(config=config, market_service=sample_market_service)

    from src.backtest.models import OptimizationResult

    opt_config_holder = []

    def mock_optimize_params(self, *args, **kwargs):
        opt_config_holder.append(self.base_engine.config)
        return OptimizationResult(
            best_params={
                "rsi_oversold": 25,
                "dip_buy_atr_multiplier": 2.0,
                "profit_take_atr_multiplier": 3.0,
                "sma_short": 50,
                "sma_long": 200,
                "profit_take_ratio": 0.5,
                "cooldown_days": 3,
                "trailing_stop_atr_multiplier": 2.5,
                "risk_free_rate": self.base_engine.config.risk_free_rate,
            },
            best_score=1.5,
            objective="sharpe",
            method="grid",
            total_combinations_tested=10,
            execution_time_seconds=0.1,
            all_results=[],
            top_candidates=[],
        )

    monkeypatch.setattr(
        "src.backtest.optimizer.StrategyOptimizer.optimize",
        mock_optimize_params,
    )
    monkeypatch.setattr(
        "src.backtest.data_loader.HistoricalDataLoader.load_data",
        lambda self, s, e, f: None,
    )

    opt_req = OptimizeRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        optimization_type="strategy_params",
        risk_free_rate=None,
    )

    result = service.run_optimization(opt_req)
    assert result is not None
    assert len(opt_config_holder) == 1
    assert opt_config_holder[0].risk_free_rate == 0.50
    assert opt_config_holder[0].cash_yield_annual_rate == 0.50
