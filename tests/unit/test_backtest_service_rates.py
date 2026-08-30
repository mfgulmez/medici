from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestRequest
from src.core.config import AppConfig
from src.services.backtest import BacktestService


def test_resolve_risk_free_rate_dynamic_from_market_service(monkeypatch):
    mock_config = AppConfig()
    mock_market_service = MagicMock()
    mock_market_service.get_policy_rate.return_value = Decimal("50.0")

    service = BacktestService(config=mock_config, market_service=mock_market_service)

    # 1. When rate is None, resolve dynamically to 0.50 from market_service
    rate = service._resolve_risk_free_rate(None)
    assert rate == 0.50
    mock_market_service.get_policy_rate.assert_called_once()


def test_resolve_risk_free_rate_explicit_override():
    mock_config = AppConfig()
    mock_market_service = MagicMock()
    mock_market_service.get_policy_rate.return_value = Decimal("50.0")

    service = BacktestService(config=mock_config, market_service=mock_market_service)

    # 2. When user explicitly supplies 0.35 or 35.0, it overrides live API
    rate_dec = service._resolve_risk_free_rate(0.35)
    assert rate_dec == 0.35

    rate_pct = service._resolve_risk_free_rate(35.0)
    assert rate_pct == 0.35
    mock_market_service.get_policy_rate.assert_not_called()


def test_resolve_risk_free_rate_fallback_on_api_failure():
    mock_config = AppConfig()
    mock_market_service = MagicMock()
    mock_market_service.get_policy_rate.side_effect = RuntimeError("TCMB API Down")

    service = BacktestService(config=mock_config, market_service=mock_market_service)

    # 3. When API fails, falls back to default 0.425 without raising an uncaught exception
    rate = service._resolve_risk_free_rate(None)
    assert rate == 0.425


def test_backtest_service_run_backtest_binds_resolved_rate(monkeypatch):
    mock_config = AppConfig()
    mock_market_service = MagicMock()
    mock_market_service.get_policy_rate.return_value = Decimal("50.0")
    mock_market_service.tefas = MagicMock()
    mock_market_service.gold = MagicMock()
    mock_market_service.tcmb = MagicMock()
    mock_market_service.bist = MagicMock()

    service = BacktestService(config=mock_config, market_service=mock_market_service)

    from src.backtest.models import BacktestResult

    def fake_run(self, funds):
        return BacktestResult(
            config=self.config,
            final_value=Decimal("100000.0"),
            total_return_pct=0.0,
            max_drawdown_pct=0.0,
            sharpe_ratio=0.0,
            sortino_ratio=0.0,
            total_trades_executed=0,
            daily_snapshots=[],
        )

    saved_holder = []
    monkeypatch.setattr("src.backtest.engine.BacktestEngine.run", fake_run)
    monkeypatch.setattr(
        "src.backtest.data_loader.HistoricalDataLoader.load_data",
        lambda self, s, e, f: None,
    )
    monkeypatch.setattr(
        "src.backtest.result_store.BacktestResultStore.save",
        lambda self, res, label=None: saved_holder.append(res) or "bt_123",
    )

    req = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=None,  # Dynamic resolution
    )

    res_dict = service.run_backtest(req)
    assert res_dict is not None
    assert len(saved_holder) == 1
    assert saved_holder[0].config.risk_free_rate == 0.50
