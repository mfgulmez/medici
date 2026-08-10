import logging
import typing
from datetime import datetime
from decimal import Decimal

from src.core.models import Holding, Trade
from src.sync.models import ParsedHolding, ParsedTrade, ReconciliationReport

logger = logging.getLogger(__name__)


def _to_naive_utc(dt: datetime) -> datetime:
    if dt is None:
        return datetime.min
    if dt.tzinfo is not None:
        from datetime import timezone
        dt = dt.astimezone(timezone.utc)
    return dt.replace(tzinfo=None)


class Reconciler:
    """
    Compares parsed bank statement data against local database portfolio state.
    """

    def __init__(
        self,
        qty_tolerance: Decimal = Decimal("0.0001"),
        cost_tolerance: Decimal = Decimal("0.01"),
    ):
        self.qty_tolerance = qty_tolerance
        self.cost_tolerance = cost_tolerance

    def reconcile(
        self,
        parsed_holdings: list[ParsedHolding],
        local_holdings: list[Holding],
        parsed_cash: Decimal,
        local_cash: Decimal,
        parsed_trades: list[ParsedTrade],
        local_trades: list[Trade],
        pending_trades: list[typing.Any] | None = None,
    ) -> ReconciliationReport:
        """
        Runs full reconciliation pipeline between bank data and local tracking state.
        """
        report = ReconciliationReport()

        # 1. Reconcile Holdings
        parsed_map = {h.asset_code: h for h in parsed_holdings}
        local_map = {lh.asset_code: lh for lh in local_holdings if lh.quantity > 0}

        # Check for new holdings (in bank statement, not in local DB)
        for code, parsed in parsed_map.items():
            if code not in local_map:
                if parsed.quantity > 0:
                    report.new_holdings.append(parsed)
            else:
                local = local_map[code]
                qty_diff = parsed.quantity - local.quantity
                cost_diff = parsed.cost_basis - local.cost_basis

                # Check quantity discrepancies
                if abs(qty_diff) > self.qty_tolerance:
                    report.quantity_diffs.append(
                        {
                            "asset_code": code,
                            "parsed": parsed.quantity,
                            "local": local.quantity,
                            "diff": qty_diff,
                        }
                    )

                # Check cost basis discrepancies
                if abs(cost_diff) > self.cost_tolerance:
                    report.cost_basis_diffs.append(
                        {
                            "asset_code": code,
                            "parsed": parsed.cost_basis,
                            "local": local.cost_basis,
                            "diff": cost_diff,
                        }
                    )

        # Check for closed holdings (in local DB, not in bank statement)
        for code in local_map:
            if code not in parsed_map:
                report.closed_holdings.append(code)

        # 2. Reconcile Cash
        report.cash_diff = parsed_cash - local_cash

        # 3. Reconcile Trades (find trades in email that are missing from local DB and pending trades)
        unmatched_trades = []

        # Deduplicate parsed trades first
        deduped_parsed_trades: list[ParsedTrade] = []
        for p_trade in parsed_trades:
            dup = False
            for existing in deduped_parsed_trades:
                if (
                    p_trade.asset_code == existing.asset_code
                    and p_trade.action == existing.action
                ):
                    qty_diff = abs(p_trade.quantity - existing.quantity)
                    price_diff = abs(p_trade.price - existing.price)
                    if (
                        qty_diff <= self.qty_tolerance
                        and price_diff <= self.cost_tolerance
                    ):
                        p_date = _to_naive_utc(p_trade.date)
                        e_date = _to_naive_utc(existing.date)
                        time_diff = abs((p_date - e_date).total_seconds())
                        if time_diff < 86400:  # 24 hours
                            dup = True
                            break
            if not dup:
                deduped_parsed_trades.append(p_trade)

        pending_list = pending_trades or []
        for p_trade in deduped_parsed_trades:
            matched = False

            # Check against recorded trades
            for l_trade in local_trades:
                if (
                    p_trade.asset_code != l_trade.asset_code
                    or p_trade.action != l_trade.action
                ):
                    continue
                qty_diff = abs(p_trade.quantity - l_trade.quantity)
                price_diff = abs(p_trade.price - l_trade.price)
                if qty_diff > self.qty_tolerance or price_diff > self.cost_tolerance:
                    continue
                p_date = _to_naive_utc(p_trade.date)
                l_date = _to_naive_utc(l_trade.date)
                time_diff = abs((p_date - l_date).total_seconds())
                if time_diff < 86400:  # 24 hours
                    matched = True
                    break

            if matched:
                continue

            # Check against pending trades to prevent duplicates on repeated runs
            for pen_trade in pending_list:
                if (
                    p_trade.asset_code != pen_trade.asset_code
                    or p_trade.action != pen_trade.action
                ):
                    continue
                qty_diff = abs(p_trade.quantity - pen_trade.quantity)
                price_diff = abs(p_trade.price - pen_trade.price)
                if qty_diff > self.qty_tolerance or price_diff > self.cost_tolerance:
                    continue
                p_date = _to_naive_utc(p_trade.date)
                pen_date = _to_naive_utc(pen_trade.date)
                time_diff = abs((p_date - pen_date).total_seconds())
                if time_diff < 86400:  # 24 hours
                    matched = True
                    break

            if not matched:
                unmatched_trades.append(p_trade)

        report.unmatched_trades = unmatched_trades
        return report
