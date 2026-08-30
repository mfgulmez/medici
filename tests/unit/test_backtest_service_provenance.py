from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestRequest
from src.core.config import AppConfig
from src.services.backtest import BacktestService


def test_backtest_service_provenance_resolution(monkeypatch):
    # Mock data loader and engine execution to quickly inspect config
    mock_config = AppConfig()
    mock_market_service = MagicMock()
    mock_market_service.tefas = MagicMock()
    mock_market_service.gold = MagicMock()
    mock_market_service.tcmb = MagicMock()
    mock_market_service.bist = MagicMock()

    service = BacktestService(config=mock_config, market_service=mock_market_service)

    # Monkeypatch engine.run to return a mock result
    from src.backtest.models import BacktestResult

    def fake_run(self, funds):
        return BacktestResult(
            config=self.config,
            final_value=Decimal("103090.0"),
            total_return_pct=3.09,
            max_drawdown_pct=12.18,
            sharpe_ratio=-6.51,
            sortino_ratio=-6.69,
            total_trades_executed=706,
            daily_snapshots=[],
        )

    monkeypatch.setattr("src.backtest.engine.BacktestEngine.run", fake_run)
    monkeypatch.setattr(
        "src.backtest.data_loader.HistoricalDataLoader.load_data",
        lambda self, s, e, f: None,
    )
    saved_result_holder = []

    def fake_save(self, res, label=None):
        saved_result_holder.append(res)
        return "bt_test_123"

    monkeypatch.setattr(
        "src.backtest.result_store.BacktestResultStore.save",
        fake_save,
    )

    req = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        enable_trend_filter=True,
        sma_short=31,
        sma_long=173,
        profit_take_ratio=0.613,
        enable_trailing_stop=True,
        trailing_stop_atr_multiplier=1.898,
        cooldown_days=8,
        source_optimization_id="opt_20260823_test",
    )

    res_dict = service.run_backtest(req)
    assert len(saved_result_holder) == 1
    cfg = saved_result_holder[0].config

    assert cfg.sma_short == 31
    assert cfg.sma_long == 173
    assert cfg.trailing_stop_atr_multiplier == 1.898
    assert cfg.profit_take_ratio == 0.613
    assert cfg.cooldown_days == 8
    assert cfg.source_optimization_id == "opt_20260823_test"
    assert res_dict["result_id"] == "bt_test_123"
