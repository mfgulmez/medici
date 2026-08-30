from datetime import date, datetime
from decimal import Decimal

from src.backtest.simulator import MockStorage
from src.core.models import AssetType, PricePoint, Signal, SignalType, TradeAction
from src.signals.engine import SignalEngine
from src.signals.models import SignalContext
from src.signals.protocols import IRule


class DummyBuyRule(IRule):
    def evaluate(self, ctx: SignalContext) -> Signal | None:
        return Signal(
            signal_type=SignalType.DIP_BUY,
            asset_code=ctx.asset_code,
            action=TradeAction.BUY,
            confidence=80,
            message="Dummy buy",
            created_at=datetime.now(),
        )


def test_asymmetric_cooldown_lockout():
    storage = MockStorage()
    engine = SignalEngine(rules=[DummyBuyRule()], storage=storage, cooldown_days=3)

    ctx = SignalContext(
        asset_code="AKBNK",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("50.0"),
        cost_basis=Decimal("0.0"),
        price_history=[PricePoint(date=date(2023, 1, 10), price=Decimal("50.0"))],
    )

    # First evaluation: no prior trades, signal is generated
    signals = engine.evaluate([ctx], as_of_date=date(2023, 1, 10))
    assert len(signals) == 1

    # Simulate execution / deactivation of the first signal (e.g. order filled)
    engine.deactivate_signal(signals[0].id)

    # 1 day later (Day 11): in cooldown (cooldown_days = 3) -> signal suppressed
    ctx_d11 = SignalContext(
        asset_code="AKBNK",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("49.0"),
        cost_basis=Decimal("0.0"),
        price_history=[PricePoint(date=date(2023, 1, 11), price=Decimal("49.0"))],
    )
    signals_d11 = engine.evaluate([ctx_d11], as_of_date=date(2023, 1, 11))
    assert len(signals_d11) == 0, "Signal should be suppressed during cooldown"

    # 4 days later (Day 14): cooldown elapsed -> signal generated
    ctx_d14 = SignalContext(
        asset_code="AKBNK",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("48.0"),
        cost_basis=Decimal("0.0"),
        price_history=[PricePoint(date=date(2023, 1, 14), price=Decimal("48.0"))],
    )
    signals_d14 = engine.evaluate([ctx_d14], as_of_date=date(2023, 1, 14))
    assert len(signals_d14) == 1, "Signal should be allowed after cooldown period"
