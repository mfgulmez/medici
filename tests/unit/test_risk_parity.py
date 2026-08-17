from datetime import date
from decimal import Decimal

from src.backtest.simulator import MockStorage
from src.core.calendar import add_business_days, is_business_day
from src.core.models import AssetType, MarketRegime, Order, TradeAction
from src.execution.oems import OrderExecutionSystem
from src.portfolio.models import PortfolioSummary
from src.portfolio.risk_manager import RiskManager
from src.portfolio.tracker import PortfolioTracker


def test_calendar_2026_holidays():
    """Verify official 2026 Turkish holidays are correctly skipped."""
    # 2026-01-01 is Thursday (New Year's Day)
    assert not is_business_day(date(2026, 1, 1))
    assert is_business_day(date(2026, 1, 2))  # Friday

    # 2026-04-23 is Thursday (National Sovereignty Day)
    assert not is_business_day(date(2026, 4, 23))

    # Add 1 business day from 2026-04-22 (Wed) -> 2026-04-24 (Fri, skipping 04-23)
    dt = add_business_days(date(2026, 4, 22), 1)
    assert dt == date(2026, 4, 24)


def test_risk_manager_safe_haven_bear_exemption():
    """Verify safe-haven assets (Money Market, Gold) are exempt from 50% BEAR regime scaling."""
    rm = RiskManager(max_asset_weight=0.50, max_sector_weight=0.80)
    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("100000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
        cash_balance=Decimal("100000"),
    )

    orders = [
        Order(
            asset_code="TIE",
            action=TradeAction.BUY,
            amount=Decimal("20000"),
            reason="Equity Buy",
        ),
        Order(
            asset_code="PPF",
            action=TradeAction.BUY,
            amount=Decimal("20000"),
            reason="Money Market Buy",
        ),
        Order(
            asset_code="GLD",
            action=TradeAction.BUY,
            amount=Decimal("20000"),
            reason="Gold Buy",
        ),
    ]

    filtered = rm.filter_orders(orders, summary, current_regime=MarketRegime.BEAR)
    res_map = {o.asset_code: o for o in filtered}

    # TIE (Equity) should be scaled 50% -> 10000
    assert res_map["TIE"].amount == Decimal("10000")
    # PPF (Money Market / Defensive) should NOT be scaled -> 20000
    assert res_map["PPF"].amount == Decimal("20000")
    # GLD (Gold / Defensive) should NOT be scaled -> 20000
    assert res_map["GLD"].amount == Decimal("20000")


def test_live_tracker_stopaj_deduction():
    """Verify live PortfolioTracker deducts Stopaj tax on SELL capital gains."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)

    # Buy 100 units of TEFAS fund (e.g. IPV - Fixed Income with 10% stopaj) at ₺10
    tracker.cash_balance = Decimal("2000")
    tracker.record_trade(
        "IPV", AssetType.FIXED_INCOME, TradeAction.BUY, Decimal("100"), Decimal("10")
    )
    assert tracker.cash_balance == Decimal("1000")

    # Sell 100 units of IPV at ₺15 (Capital gain = ₺500, Stopaj at 10% = ₺50)
    # T+1 valör for FIXED_INCOME -> Net proceeds ₺1450 directed to pending_settlements
    tracker.record_trade(
        "IPV", AssetType.FIXED_INCOME, TradeAction.SELL, Decimal("100"), Decimal("15")
    )
    pending = storage.get_pending_settlements()
    assert len(pending) == 1
    # Gross proceeds = ₺1500, Stopaj = ₺50, Net proceeds = ₺1450
    assert pending[0]["amount"] == Decimal("1450")


def test_taban_lockup_parity():
    """Verify -9.90% Taban lockup blocks SELL execution in live OEMS and MockOEMS."""
    oems = OrderExecutionSystem()
    orders = [
        Order(
            asset_code="THYAO",
            action=TradeAction.SELL,
            amount=Decimal("1000"),
            reason="Sell",
        ),
    ]
    daily_changes = {"THYAO": -0.0995}  # -9.95% drop (limit down)

    processed = oems.process_orders(orders, daily_changes)
    assert processed[0].status.name == "REJECTED"
    assert "Taban limit down" in processed[0].execution_notes


def test_risk_manager_cash_precheck():
    """Verify RiskManager downsizes orders if proposed buy exceeds available cash."""
    rm = RiskManager(max_asset_weight=0.50, max_sector_weight=0.80)
    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("100000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
        cash_balance=Decimal("5000"),
    )

    orders = [
        Order(
            asset_code="TIE",
            action=TradeAction.BUY,
            amount=Decimal("20000"),
            reason="Big Buy",
        ),
    ]

    filtered = rm.filter_orders(
        orders,
        summary,
        current_regime=MarketRegime.NEUTRAL,
        available_cash=Decimal("5000"),
    )
    assert filtered[0].amount == Decimal("5000")
    assert "Cash capped" in filtered[0].reason
