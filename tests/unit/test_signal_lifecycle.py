import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestConfig
from src.backtest.simulator import MockMarketService, MockOEMS, MockStorage
from src.core.models import AssetType, PricePoint, Signal, SignalType, TradeAction
from src.portfolio.tracker import PortfolioTracker
from src.signals.engine import SignalEngine
from src.signals.models import SignalContext
from src.signals.protocols import IRule


class MockRSIRule(IRule):
    def __init__(self, action: TradeAction = TradeAction.BUY):
        self.action = action

    def evaluate(self, ctx: SignalContext) -> Signal | None:
        return Signal(
            id=str(uuid.uuid4()),
            signal_type=SignalType.RSI,
            asset_code=ctx.asset_code,
            action=self.action,
            confidence=75,
            message="RSI oversold",
            created_at=datetime.combine(
                ctx.price_history[-1].date if ctx.price_history else date(2023, 1, 1),
                datetime.min.time(),
                tzinfo=UTC,
            )
            if ctx.price_history
            else datetime.now(UTC),
            is_active=True,
        )


def test_signal_engine_ttl_expiration() -> None:
    """Verify that signals older than signal_ttl_days expire and do not block new signals."""
    storage = MockStorage()
    rule = MockRSIRule(TradeAction.BUY)
    engine = SignalEngine(
        rules=[rule], storage=storage, signal_ttl_days=5, cooldown_days=0
    )

    # Day 1: 2023-01-01
    ctx1 = SignalContext(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("100.0"),
        cost_basis=Decimal("0.0"),
        price_history=[PricePoint(date=date(2023, 1, 1), price=Decimal("100.0"))],
    )

    signals_day1 = engine.evaluate([ctx1], as_of_date=date(2023, 1, 1))
    assert len(signals_day1) == 1
    assert signals_day1[0].asset_code == "THYAO"

    # Day 3: Within TTL (2 days elapsed <= 5 days) -> Deduplication should block duplicate signal
    ctx3 = SignalContext(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("98.0"),
        cost_basis=Decimal("0.0"),
        price_history=[PricePoint(date=date(2023, 1, 3), price=Decimal("98.0"))],
    )
    signals_day3 = engine.evaluate([ctx3], as_of_date=date(2023, 1, 3))
    assert len(signals_day3) == 0  # Blocked by active non-expired signal

    # Day 7: Beyond TTL (6 days elapsed > 5 days) -> Day 1 signal expires, fresh signal emitted!
    ctx7 = SignalContext(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("95.0"),
        cost_basis=Decimal("0.0"),
        price_history=[PricePoint(date=date(2023, 1, 7), price=Decimal("95.0"))],
    )
    signals_day7 = engine.evaluate([ctx7], as_of_date=date(2023, 1, 7))
    assert len(signals_day7) == 1
    assert signals_day7[0].asset_code == "THYAO"


def test_mock_oems_deactivates_signals_on_execution() -> None:
    """Verify that MockOEMS.execute_trade deactivates active signals for the traded asset."""
    storage = MockStorage()
    tracker = PortfolioTracker(storage)
    storage.tracker = tracker
    tracker.cash_balance = Decimal("100000.0")

    loader = MagicMock()
    loader.get_volume = MagicMock(return_value=1_000_000.0)
    loader.get_price = MagicMock(return_value=Decimal("100.0"))
    market = MockMarketService(loader)
    market.set_date(date(2023, 1, 1))
    market.get_latest_price = MagicMock(return_value=Decimal("100.0"))

    cfg = BacktestConfig(
        start_date=date(2023, 1, 1),
        end_date=date(2023, 1, 10),
        initial_capital=Decimal("100000.0"),
    )
    oems = MockOEMS(tracker, market, cfg)

    # Save an active signal for AKBNK
    sig = Signal(
        id="sig-1",
        signal_type=SignalType.RSI,
        asset_code="AKBNK",
        action=TradeAction.BUY,
        confidence=80,
        message="Buy AKBNK",
        created_at=datetime(2023, 1, 1, tzinfo=UTC),
        is_active=True,
    )
    storage.save_signal(sig)
    assert len(storage.get_signals(active_only=True)) == 1

    # Execute a BUY trade on AKBNK
    oems.execute_trade(
        asset_code="AKBNK",
        asset_type=AssetType.EQUITY,
        action=TradeAction.BUY,
        quantity=Decimal("10"),
    )

    # Active signal should now be deactivated
    active = storage.get_signals(active_only=True)
    assert len(active) == 0


def test_point_in_time_hygiene_no_future_leakage() -> None:
    """Verify that evaluating at date t does not query or expire signals created in future (t+1)."""
    storage = MockStorage()
    rule = MockRSIRule(TradeAction.BUY)
    engine = SignalEngine(rules=[rule], storage=storage, signal_ttl_days=5)

    # Insert a future signal (t = 2023-01-10)
    future_sig = Signal(
        id="future-sig",
        signal_type=SignalType.RSI,
        asset_code="BIMAS",
        action=TradeAction.BUY,
        confidence=80,
        message="Future signal",
        created_at=datetime(2023, 1, 10, tzinfo=UTC),
        is_active=True,
    )
    storage.save_signal(future_sig)

    # Evaluating at t = 2023-01-01 should not consider future_sig as expired or invalid
    active = engine.get_active_signals(as_of_date=date(2023, 1, 1))
    assert future_sig in active
