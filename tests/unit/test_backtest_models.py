import pytest
from pydantic import ValidationError

from src.backtest.models import BacktestConfig, BacktestRequest


def test_backtest_request_valid_sma():
    req = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        enable_trend_filter=True,
        sma_short=31,
        sma_long=173,
    )
    assert req.sma_short == 31
    assert req.sma_long == 173


def test_backtest_request_coerces_float_sma():
    req = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        enable_trend_filter=True,
        sma_short=31.84,
        sma_long=173.2,
    )
    assert req.sma_short == 32
    assert req.sma_long == 173


def test_backtest_request_rejects_inverted_sma():
    with pytest.raises(ValidationError) as exc_info:
        BacktestRequest(
            start_date="2023-01-01",
            end_date="2024-01-01",
            funds_to_trade=["AKBNK"],
            enable_trend_filter=True,
            sma_short=200,
            sma_long=50,
        )
    assert "must be strictly less than" in str(exc_info.value)


def test_backtest_request_rejects_equal_sma():
    with pytest.raises(ValidationError) as exc_info:
        BacktestRequest(
            start_date="2023-01-01",
            end_date="2024-01-01",
            funds_to_trade=["AKBNK"],
            enable_trend_filter=True,
            sma_short=50,
            sma_long=50,
        )
    assert "must be strictly less than" in str(exc_info.value)


def test_backtest_request_allows_inverted_sma_when_trend_filter_disabled():
    req = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        enable_trend_filter=False,
        sma_short=200,
        sma_long=50,
    )
    assert req.enable_trend_filter is False


def test_backtest_config_defaults():
    import datetime
    from decimal import Decimal

    cfg = BacktestConfig(
        start_date=datetime.date(2023, 1, 1),
        end_date=datetime.date(2024, 1, 1),
        initial_capital=Decimal("100000.0"),
    )
    assert cfg.sma_short == 50
    assert cfg.sma_long == 200
    assert cfg.trailing_stop_atr_multiplier == 2.5
    assert cfg.profit_take_ratio == 0.50
    assert cfg.min_holding_bars == 2


def test_backtest_request_risk_free_rate_optional_and_normalized():
    from src.backtest.models import OptimizeRequest

    # Case 1: None is preserved (for dynamic resolution by service)
    req_none = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=None,
    )
    assert req_none.risk_free_rate is None

    # Case 2: Percentage input is normalized to decimal (50.0 -> 0.50)
    req_pct = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=50.0,
    )
    assert req_pct.risk_free_rate == 0.50

    # Case 3: Decimal input is preserved (0.45 -> 0.45)
    req_dec = BacktestRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=0.45,
    )
    assert req_dec.risk_free_rate == 0.45

    # Case 4: OptimizeRequest also supports optional None and normalization
    opt_req = OptimizeRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=None,
    )
    assert opt_req.risk_free_rate is None

    opt_pct = OptimizeRequest(
        start_date="2023-01-01",
        end_date="2024-01-01",
        funds_to_trade=["AKBNK"],
        risk_free_rate=50.0,
    )
    assert opt_pct.risk_free_rate == 0.50

