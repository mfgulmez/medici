import uuid
from decimal import Decimal

from src.core.models import ExecutionStatus, Order, OrderOrigin, OrderType, TradeAction


class OrderNettingBasket:
    """Internal crossing and netting engine consolidating tactical alpha and rebalance drift orders.

    Rules (ADR 0018):
    1. Consolidates multiple orders for the same ticker into a single net order.
    2. Opposite directions net out: |Buy Amount - Sell Amount|.
       - If Buy == Sell, the net order amount is 0 and the order is suppressed.
       - If Buy > Sell, net direction is BUY for (Buy - Sell).
       - If Sell > Buy, net direction is SELL for (Sell - Buy).
    3. Same directions combine additively: Buy1 + Buy2, or Sell1 + Sell2.
    4. Preserves attribution notes for post-trade transaction cost auditing.
    """

    @classmethod
    def net_orders(
        cls,
        alpha_orders: list[Order],
        rebalance_orders: list[Order],
    ) -> list[Order]:
        """Nets and consolidates alpha and rebalance orders."""
        all_orders = [
            o
            for o in alpha_orders + rebalance_orders
            if o.status != ExecutionStatus.REJECTED
        ]
        if not all_orders:
            return []

        # Group by asset_code
        by_ticker: dict[str, list[Order]] = {}
        for o in all_orders:
            by_ticker.setdefault(o.asset_code, []).append(o)

        netted_orders: list[Order] = []

        for ticker, orders in by_ticker.items():
            buy_total = Decimal("0")
            sell_total = Decimal("0")
            reasons = []

            for o in orders:
                reasons.append(f"{o.action.value} {o.amount} ({o.reason})")
                if o.action == TradeAction.BUY:
                    buy_total += o.amount
                elif o.action == TradeAction.SELL:
                    sell_total += o.amount

            if buy_total == sell_total:
                # Completely crossed / offset - 0 net order
                continue

            if buy_total > sell_total:
                net_amount = buy_total - sell_total
                net_action = TradeAction.BUY
            else:
                net_amount = sell_total - buy_total
                net_action = TradeAction.SELL

            cross_amount = min(buy_total, sell_total)
            crossing_note = (
                f" [Internal Crossing: {cross_amount:.2f} TL zero friction]"
                if cross_amount > Decimal("0")
                else ""
            )

            notes = (
                f"Netting Consolidation: {' + '.join(reasons)}{crossing_note}"
                if len(orders) > 1
                else orders[0].execution_notes
            )
            primary_reason = (
                f"Consolidated Net {net_action.value}"
                if len(orders) > 1
                else orders[0].reason
            )

            parent_ids = [o.id for o in orders]
            if len(orders) == 1:
                origin = orders[0].origin
                signal_id = orders[0].signal_id
                strategy_profile_id = orders[0].strategy_profile_id
                parameter_hash = orders[0].parameter_hash
            else:
                origin = OrderOrigin.NET_CONSOLIDATED
                signal_id = None
                strategy_profile_id = None
                parameter_hash = ""

            net_order = Order(
                id=str(uuid.uuid4()),
                asset_code=ticker,
                action=net_action,
                amount=net_amount,
                reason=primary_reason,
                status=ExecutionStatus.PENDING,
                execution_notes=notes,
                order_type=OrderType.MARKET,
                origin=origin,
                signal_id=signal_id,
                strategy_profile_id=strategy_profile_id,
                parameter_hash=parameter_hash,
                parent_order_ids=parent_ids,
            )
            netted_orders.append(net_order)

        return netted_orders
