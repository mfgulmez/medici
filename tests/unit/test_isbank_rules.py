from decimal import Decimal
from datetime import date, datetime
import pytest
from unittest.mock import MagicMock

from src.core.models import MarketRegime, SignalType, TradeAction, AssetType, PricePoint, Holding
from src.signals.rules import StrategyRules
from src.signals.models import SignalContext
from src.market.adapters.tefas_adapter import TEFASAdapter
from src.portfolio.valuator import PortfolioValuator


def test_check_taban_lockup_triggered():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code='TIE',
        asset_type=AssetType.EQUITY,
        current_price=Decimal('9.00'),  # -10% from 10.00 (taban)
        cost_basis=Decimal('10.00'),
        price_history=[
            PricePoint(date=date(2026, 7, 20), price=Decimal('10.00')),
            PricePoint(date=date(2026, 7, 21), price=Decimal('9.00')),
        ],
        policy_rate=Decimal('0.50'),
        inflation_rate=0.32,
    )
    sig = rules.check_taban_lockup(ctx)
    assert sig is not None
    assert sig.signal_type == SignalType.TABAN_LOCKUP
    assert sig.action == TradeAction.SELL
    assert sig.confidence == 95
    assert 'Taban limit down' in sig.message


def test_check_taban_lockup_not_triggered():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code='TIE',
        asset_type=AssetType.EQUITY,
        current_price=Decimal('9.50'),  # -5% from 10.00
        cost_basis=Decimal('10.00'),
        price_history=[
            PricePoint(date=date(2026, 7, 20), price=Decimal('10.00')),
            PricePoint(date=date(2026, 7, 21), price=Decimal('9.50')),
        ],
        policy_rate=Decimal('0.50'),
        inflation_rate=0.32,
    )
    sig = rules.check_taban_lockup(ctx)
    assert sig is None


def test_check_cutoff_warning_after_1330():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code='TIE',
        asset_type=AssetType.EQUITY,
        current_price=Decimal('10.00'),
        cost_basis=Decimal('10.00'),
        price_history=[],
        policy_rate=Decimal('0.50'),
        inflation_rate=0.32,
    )
    eval_dt = datetime(2026, 7, 22, 14, 15)  # 14:15 PM (after 13:30)
    sig = rules.check_cutoff_warning(ctx, eval_time=eval_dt)
    assert sig is not None
    assert sig.signal_type == SignalType.CUTOFF_WARNING
    assert '13:30 TEFAS cutoff' in sig.message


def test_check_cutoff_warning_before_1330():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code='TIE',
        asset_type=AssetType.EQUITY,
        current_price=Decimal('10.00'),
        cost_basis=Decimal('10.00'),
        price_history=[],
        policy_rate=Decimal('0.50'),
        inflation_rate=0.32,
    )
    eval_dt = datetime(2026, 7, 22, 11, 45)  # 11:45 AM (before 13:30)
    sig = rules.check_cutoff_warning(ctx, eval_time=eval_dt)
    assert sig is None


def test_tefas_adapter_get_fund_valor_fallback():
    adapter = TEFASAdapter()
    res = adapter.get_fund_valor('INVALID_FUND_XYZ')
    assert 'buy_valor_days' in res
    assert 'sell_valor_days' in res
    assert isinstance(res['buy_valor_days'], int)
    assert isinstance(res['sell_valor_days'], int)


def test_portfolio_valuator_stopaj_and_usd():
    mock_tracker = MagicMock()
    mock_tracker.get_holdings.return_value = [
        Holding(asset_code='TIV', asset_type=AssetType.MONEY_MARKET, quantity=Decimal('100'), cost_basis=Decimal('10.00'), purchase_date=date(2026, 1, 1)),
        Holding(asset_code='TIE', asset_type=AssetType.EQUITY, quantity=Decimal('50'), cost_basis=Decimal('20.00'), purchase_date=date(2026, 1, 1)),
    ]

    mock_market = MagicMock()
    # TIV price goes 10.00 -> 12.00 (+200 profit). Stopaj 10% -> net profit 180
    # TIE price goes 20.00 -> 25.00 (+250 profit). Stopaj 0% -> net profit 250
    mock_market.get_fund_price.side_effect = lambda code: Decimal('12.00') if code == 'TIV' else Decimal('25.00')
    mock_market.get_exchange_rate.return_value = Decimal('35.00')  # USD/TRY = 35.00

    mock_storage = MagicMock()
    mock_storage.get_cash_balance.return_value = Decimal('0')

    valuator = PortfolioValuator(tracker=mock_tracker, market_data=mock_market, storage=mock_storage)
    summary = valuator.get_portfolio_summary()

    # Total value = (100*12) + (50*25) = 1200 + 1250 = 2450
    # Total cost = (100*10) + (50*20) = 1000 + 1000 = 2000
    # Gross return = 450
    assert summary.total_value == Decimal('2450')
    assert summary.total_cost == Decimal('2000')
    assert summary.total_return == Decimal('450')

    # Net P&L: TIV net = 200 * 0.9 = 180. TIE net = 250. Total net = 430
    assert summary.net_total_return == Decimal('430')

    # USD performance: Total value USD = 2450 / 35 = 70.0
    assert summary.total_value_usd == Decimal('70')
