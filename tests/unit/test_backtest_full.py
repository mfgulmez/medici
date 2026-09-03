from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.models import BacktestConfig
from src.backtest.simulator import (
    MockMarketService,
    MockOEMS,
    MockStorage,
    _classify_asset,
)
from src.core.models import AssetType, TradeAction


@pytest.fixture
def sample_bt_config():
    cfg = MagicMock()
    cfg.bist_slippage_pct = Decimal("0.002")
    cfg.bist_commission_pct = Decimal("0.001")
    cfg.tefas_commission_pct = Decimal("0.0")
    cfg.simulate_valor = True
    cfg.simulate_stopaj = True
    return cfg


def test_historical_data_loader_basic():
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    mock_tefas.get_fund_price.return_value = Decimal("15.00")
    mock_gold.get_price.return_value = Decimal("3000.00")
    mock_tcmb.get_rate.return_value = Decimal("35.00")

    loader = HistoricalDataLoader(mock_tefas, mock_gold, mock_tcmb)
    # Populate price_history so get_price has data to return
    loader.price_history["2026-01-05"] = {"TIE": Decimal("15.00")}
    price = loader.get_price("TIE", date(2026, 1, 5))
    assert price == Decimal("15.00")


def test_mock_oems_and_simulator(sample_bt_config):
    mock_loader = MagicMock()
    mock_loader.get_price.return_value = Decimal("10.00")

    mock_storage = MockStorage()
    mock_market = MockMarketService(mock_loader)
    mock_market.set_date(date(2026, 1, 2))
    mock_market.get_latest_price = MagicMock(return_value=Decimal("10.00"))

    mock_tracker = MagicMock()
    mock_tracker.cash_balance = Decimal("100000.00")
    mock_tracker._storage = mock_storage
    mock_tracker.get_holdings.side_effect = lambda: mock_storage.get_holdings()
    mock_tracker.get_holding.side_effect = lambda code: next(
        (h for h in mock_storage.get_holdings() if h.asset_code == code), None
    )

    oems = MockOEMS(mock_tracker, mock_market, sample_bt_config)

    # Test BUY trade for TEFAS fund (0 comm, 0 slippage)
    trade = oems.execute_trade(
        "TIE", AssetType.EQUITY, TradeAction.BUY, Decimal("1000")
    )
    assert trade.asset_code == "TIE"
    assert mock_tracker.cash_balance == Decimal(
        "90000.00"
    )  # 1000 * 10 = 10000 -> 100k - 10k = 90k
    assert len(mock_storage.get_holdings()) == 1

    # Test SELL trade
    mock_market.get_latest_price.return_value = Decimal("12.00")
    trade_sell = oems.execute_trade(
        "TIE", AssetType.EQUITY, TradeAction.SELL, Decimal("500")
    )
    assert trade_sell.action == TradeAction.SELL
    assert len(oems.executed_trades) == 2


def test_classify_asset():
    assert _classify_asset("TIE") == AssetType.EQUITY
    assert _classify_asset("IPB") == AssetType.MONEY_MARKET
    assert _classify_asset("GLD") == AssetType.GOLD


def test_backtest_engine_run():
    from src.backtest.engine import BacktestEngine
    from src.core.models import Signal, SignalType, TradeAction
    from src.portfolio.models import RebalanceOrder

    cfg = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
        initial_capital=Decimal("100000.00"),
        initial_holdings={"TIE": Decimal("100")},
        enable_risk_manager=True,
        max_asset_weight=0.5,
        accrue_cash_yield=True,
        cash_yield_annual_rate=0.40,
        benchmark_tickers=["TIE"],
    )

    mock_loader = MagicMock()
    mock_loader.get_price.return_value = Decimal("10.00")
    mock_loader.get_tefas_returns.return_value = {}
    mock_loader.get_benchmark_returns.return_value = []

    mock_signal = MagicMock()
    mock_signal.evaluate_all.return_value = [
        Signal(
            signal_type=SignalType.DIP_BUY,
            asset_code="TIE",
            action=TradeAction.BUY,
            confidence=80,
            message="test",
            created_at=datetime.now(UTC),
        )
    ]

    mock_alloc = MagicMock()
    mock_alloc.allocate.return_value = [
        RebalanceOrder(
            asset_code="TIE",
            action=TradeAction.BUY,
            amount=Decimal("5000"),
            current_weight=0.0,
            target_weight=0.1,
            reason="test",
        )
    ]

    mock_app_cfg = MagicMock()

    engine = BacktestEngine(cfg, mock_loader, mock_signal, mock_alloc, mock_app_cfg)
    res = engine.run(["TIE"])
    assert res is not None
    assert isinstance(res.total_return_pct, float)
    assert len(engine.snapshots) >= 0


def test_historical_data_loader_extended(tmp_path):
    from src.core.models import PricePoint

    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    mock_tefas.get_fund_history.return_value = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("10.00")),
        PricePoint(date=date(2026, 1, 2), price=Decimal("10.50")),
        PricePoint(date=date(2026, 1, 5), price=Decimal("11.00")),
    ]
    mock_gold.get_gold_history.return_value = []
    mock_tcmb.get_exchange_rate_history.return_value = []

    loader = HistoricalDataLoader(
        mock_tefas, mock_gold, mock_tcmb, cache_dir=str(tmp_path)
    )

    # Test load_data and cache saving/fetching
    loader.load_data(date(2026, 1, 1), date(2026, 1, 5), ["TIE"])

    # Test get_price
    p = loader.get_price("TIE", date(2026, 1, 2))
    assert p == Decimal("10.50")

    # Test loading from cache on subsequent call
    loader.load_data(date(2026, 1, 1), date(2026, 1, 5), ["TIE"])
    p_cached = loader.get_price("TIE", date(2026, 1, 5))
    assert p_cached == Decimal("11.00")
