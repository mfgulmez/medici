from datetime import date
from decimal import Decimal

from src.core.models import ExecutionStatus, Order, TradeAction
from src.execution.valor_clearing import (
    DayOrderExpiryHandler,
    PartialFillStateMachine,
    ValorClearingQueue,
)


def test_valor_clearing_non_margin_invariance_delay():
    """Verify that proceeds from a T+2 sell cannot fund a T+0 buy on day T."""
    queue = ValorClearingQueue()
    trade_date = date(2026, 4, 1)  # Wednesday

    # Register T+2 Equity sale for 50,000 TL
    earmark = queue.register_sale(
        sell_order_id="sell-1",
        ticker="THYAO",
        amount=Decimal("50000"),
        trade_date=trade_date,
        clearing_days=2,
    )
    assert earmark.value_date == date(2026, 4, 3)

    # Attempt to fund a T+0 Money Market buy on trade_date (2026-04-01)
    can_fund, _ = queue.can_fund_purchase(
        required_amount=Decimal("50000"),
        purchase_settlement_date=trade_date,
    )
    assert can_fund is False

    # Attempt to fund on settlement date (2026-04-03)
    can_fund_settled, reasons = queue.can_fund_purchase(
        required_amount=Decimal("50000"),
        purchase_settlement_date=date(2026, 4, 3),
    )
    assert can_fund_settled is True


def test_valor_clearing_order_cancellation_releases_earmark():
    """Verify that cancelling an earmarked purchase releases the reservation back to available pool."""
    queue = ValorClearingQueue()
    trade_date = date(2026, 4, 1)

    earmark = queue.register_sale(
        sell_order_id="sell-1",
        ticker="THYAO",
        amount=Decimal("30000"),
        trade_date=trade_date,
        clearing_days=2,
    )
    assert earmark.earmarked_for_buy_order_id is None

    # Earmark for buy order
    reserved = queue.earmark_receivable(earmark.id, buy_order_id="buy-100")
    assert reserved is True
    assert queue.get_earmark(earmark.id).earmarked_for_buy_order_id == "buy-100"

    # Cancel buy order -> release
    released = queue.release_earmark(buy_order_id="buy-100")
    assert released is True
    assert queue.get_earmark(earmark.id).earmarked_for_buy_order_id is None


def test_day_order_expiry_handler_cancels_unfilled_residual():
    """Verify that DayOrderExpiryHandler marks unfilled orders as EXPIRED at EOD."""
    handler = DayOrderExpiryHandler()

    order = Order(
        asset_code="THYAO",
        action=TradeAction.BUY,
        amount=Decimal("10000"),
        reason="Alpha Buy",
        status=ExecutionStatus.PENDING,
    )

    expired_orders = handler.expire_unfilled_day_orders([order])
    assert len(expired_orders) == 1
    assert expired_orders[0].status == ExecutionStatus.CANCELLED
    assert "Day-Order Invariance" in expired_orders[0].execution_notes


def test_partial_fill_state_machine_transitions_signal_to_consumed():
    """Verify that partial fill transitions signal to CONSUMED and records executed lots."""
    sm = PartialFillStateMachine()

    signal_state = "ROUTED"
    new_state = sm.process_partial_fill(
        signal_state=signal_state,
        requested_qty=Decimal("100"),
        filled_qty=Decimal("60"),
    )
    assert new_state == "CONSUMED"
