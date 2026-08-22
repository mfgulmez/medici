from decimal import Decimal

from src.portfolio.risk_manager import RiskManager


def test_trailing_stop_on_variable_tefas_fund():
    """Verify 3.5% trailing stop triggers when variable fund price drops >= 3.5% from peak."""
    rm = RiskManager()

    # Peak price 100 TL, current price 96.4 TL (3.6% drop) -> Triggers trailing stop
    res = rm.evaluate_exit_guardrails(
        asset_code="TI3",
        current_price=Decimal("96.40"),
        entry_price=Decimal("95.00"),
        peak_price=Decimal("100.00"),
    )
    assert res.should_exit is True
    assert res.exit_type == "TRAILING_STOP"
    assert res.current_loss_pct >= 3.5

    # Peak price 100 TL, current price 97.0 TL (3.0% drop) -> Does NOT trigger
    res_no = rm.evaluate_exit_guardrails(
        asset_code="TI3",
        current_price=Decimal("97.00"),
        entry_price=Decimal("95.00"),
        peak_price=Decimal("100.00"),
    )
    assert res_no.should_exit is False


def test_hard_stop_on_bist_equities():
    """Verify 5% (or ATR-based) hard stop triggers on BIST equity."""
    rm = RiskManager()

    # Entry 100 TL, current 94.5 TL (5.5% drop) -> Triggers hard stop
    res = rm.evaluate_exit_guardrails(
        asset_code="THYAO",
        current_price=Decimal("94.50"),
        entry_price=Decimal("100.00"),
        peak_price=Decimal("102.00"),
    )
    assert res.should_exit is True
    assert res.exit_type == "HARD_STOP"

    # With ATR of 1.5 TL (2 * ATR = 3.0 TL -> 3% stop)
    res_atr = rm.evaluate_exit_guardrails(
        asset_code="THYAO",
        current_price=Decimal("96.50"),
        entry_price=Decimal("100.00"),
        peak_price=Decimal("100.00"),
        atr=Decimal("1.50"),
    )
    assert res_atr.should_exit is True
    assert res_atr.exit_type == "HARD_STOP"
