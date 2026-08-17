import logging
import typing
from datetime import UTC, datetime
from decimal import Decimal

from src.core.models import AssetType, PortfolioSnapshot
from src.core.ports import MarketDataPort
from src.core.taxonomy import TaxonomyRegistry
from src.portfolio.models import HoldingSummary, PortfolioSummary
from src.portfolio.tracker import HoldingsReader

logger = logging.getLogger(__name__)


def to_decimal(val: typing.Any) -> Decimal:
    """Safely convert a raw value to Decimal."""
    if val is None or str(val).strip() == "":
        return Decimal("0")
    try:
        return Decimal(str(val))
    except Exception:
        return Decimal("0")


class PortfolioValuator:
    """Calculates real-time portfolio value and performance."""

    def __init__(
        self,
        tracker: HoldingsReader,
        market_data: MarketDataPort,
        storage: typing.Any = None,
    ):
        self._tracker = tracker
        self._market = market_data
        self._storage = storage
        self._summary_cache: PortfolioSummary | None = None
        self._summary_cache_ts = 0.0
        self._summary_cache_ttl = 30  # 30 seconds

    def invalidate_cache(self) -> None:
        self._summary_cache = None
        self._summary_cache_ts = 0.0

    def get_portfolio_summary(self) -> PortfolioSummary:
        """Get full portfolio summary with current valuations.
        1. Get all holdings from tracker
        2. For each holding, get current price from market data
        3. Calculate current value, P&L, weight
        4. Return PortfolioSummary
        """
        import time

        now = time.time()
        if (
            self._summary_cache is not None
            and (now - self._summary_cache_ts) < self._summary_cache_ttl
        ):
            return self._summary_cache

        holdings = self._tracker.get_holdings()

        if not holdings:
            cash_balance = (
                self._storage.get_cash_balance() if self._storage else Decimal("0")
            )
            return PortfolioSummary(
                total_value=cash_balance,
                total_cost=Decimal("0"),
                total_return=Decimal("0"),
                total_return_pct=0.0,
                holdings=[],
                allocation={},
                cash_balance=cash_balance,
            )

        holding_summaries = []
        total_value = Decimal("0")
        total_cost = Decimal("0")
        total_net_pnl = Decimal("0")

        for holding in holdings:
            try:
                raw_p = Decimal("0")
                if holding.asset_type == AssetType.GOLD:
                    raw_p = self._market.get_gold_price()
                elif holding.asset_type in (AssetType.CASH, AssetType.DEPOSIT):
                    raw_p = Decimal("1.0")
                elif holding.asset_type == AssetType.CURRENCY:
                    raw_p = self._market.get_exchange_rate(holding.asset_code)
                elif (
                    holding.asset_type in (AssetType.IPO, AssetType.EQUITY)
                    and len(holding.asset_code) > 3
                ):
                    raw_p = self._market.get_stock_price(holding.asset_code)
                    if to_decimal(raw_p) == Decimal("0"):
                        raw_p = self._market.get_fund_price(holding.asset_code)
                else:
                    raw_p = self._market.get_fund_price(holding.asset_code)

                current_price = to_decimal(raw_p)
                if current_price == Decimal("0"):
                    current_price = holding.cost_basis
            except Exception as e:
                logger.warning(f"Failed to fetch price for {holding.asset_code}: {e}")
                current_price = holding.cost_basis

            current_value = holding.quantity * current_price
            cost = holding.quantity * holding.cost_basis
            pnl = current_value - cost
            pnl_pct = float(pnl / cost) if cost > Decimal("0") else 0.0

            # Determine stopaj and valör parameters by asset type
            taxonomy = TaxonomyRegistry.get_taxonomy(
                holding.asset_type, holding.asset_code
            )
            stopaj_rate = float(taxonomy.stopaj_rate)
            buy_val = taxonomy.valor_buy_days
            sell_val = taxonomy.valor_sell_days
            # Calculate net P&L after stopaj withholding tax
            if pnl > Decimal("0"):
                net_pnl = pnl * (Decimal("1") - Decimal(str(stopaj_rate)))
            else:
                net_pnl = pnl
            net_pnl_pct = float(net_pnl / cost) if cost > Decimal("0") else 0.0

            total_value += current_value
            total_cost += cost
            total_net_pnl += net_pnl

            summary = HoldingSummary(
                asset_code=holding.asset_code,
                asset_type=holding.asset_type,
                quantity=holding.quantity,
                cost_basis=holding.cost_basis,
                current_price=current_price,
                current_value=current_value,
                pnl=pnl,
                pnl_pct=pnl_pct,
                weight=0.0,  # calculated later
                net_pnl=net_pnl,
                net_pnl_pct=net_pnl_pct,
                buy_valor_days=buy_val,
                sell_valor_days=sell_val,
                stopaj_rate=stopaj_rate,
            )
            holding_summaries.append(summary)

        # Include cash balance and pending cash in total portfolio value
        cash_balance = Decimal("0")
        if self._storage:
            try:
                cb = self._storage.get_cash_balance()
                if isinstance(cb, (Decimal, int, float, str)):
                    cash_balance = Decimal(str(cb))
            except Exception as _e:
                pass

        pending_cash = Decimal("0")
        if self._storage:
            try:
                pc = self._storage.get_pending_cash()
                if isinstance(pc, (Decimal, int, float, str)):
                    pending_cash = Decimal(str(pc))
            except Exception as _e:
                pass

        total_value_with_cash = total_value + cash_balance + pending_cash

        allocation = {}
        if total_value_with_cash > Decimal("0"):
            for summary in holding_summaries:
                summary.weight = float(summary.current_value / total_value_with_cash)
                allocation[summary.asset_code] = summary.weight
            if cash_balance > Decimal("0"):
                allocation["CASH"] = float(cash_balance / total_value_with_cash)
            if pending_cash > Decimal("0"):
                allocation["PENDING_CASH"] = float(pending_cash / total_value_with_cash)

        total_return = total_value - total_cost
        total_return_pct = (
            float(total_return / total_cost) if total_cost > Decimal("0") else 0.0
        )

        net_total_return = total_net_pnl
        net_total_return_pct = (
            float(net_total_return / total_cost) if total_cost > Decimal("0") else 0.0
        )

        # USD Performance Calculation
        try:
            usd_rate = self._market.get_exchange_rate("USD")
            if usd_rate <= Decimal("0"):
                usd_rate = Decimal("1.0")
        except Exception:
            usd_rate = Decimal("1.0")

        total_value_usd = total_value_with_cash / usd_rate
        total_cost_usd = (
            total_cost / usd_rate if total_cost > Decimal("0") else Decimal("1.0")
        )
        total_return_usd = total_return / usd_rate
        total_return_usd_pct = (
            float(total_return_usd / total_cost_usd)
            if total_cost_usd > Decimal("0")
            else 0.0
        )

        summary_res = PortfolioSummary(
            total_value=total_value_with_cash,
            total_cost=total_cost,
            total_return=total_return,
            total_return_pct=total_return_pct,
            holdings=holding_summaries,
            allocation=allocation,
            cash_balance=cash_balance,
            pending_cash=pending_cash,
            net_total_return=net_total_return,
            net_total_return_pct=net_total_return_pct,
            total_value_usd=total_value_usd,
            total_return_usd=total_return_usd,
            total_return_usd_pct=total_return_usd_pct,
        )
        self._summary_cache = summary_res
        self._summary_cache_ts = now
        return summary_res

    def get_portfolio_snapshot(self) -> PortfolioSnapshot:
        """Generate a PortfolioSnapshot for storage/charting.
        Uses get_portfolio_summary() and converts to PortfolioSnapshot format.
        """
        summary = self.get_portfolio_summary()
        holdings_dict = {h.asset_code: h.current_value for h in summary.holdings}

        return PortfolioSnapshot(
            timestamp=datetime.now(UTC),
            total_value=summary.total_value,
            holdings=holdings_dict,
            allocation=summary.allocation,
            daily_pnl=Decimal(
                "0"
            ),  # Simplified for snapshot without historical context
        )

    def get_return_vs_inflation(
        self, inflation_rate: float = 0.32
    ) -> dict[typing.Any, typing.Any]:
        """Compare portfolio return against inflation.
        Returns: {
            'portfolio_return_pct': float,
            'inflation_rate': float,
            'real_return': float,
            'beating_inflation': bool
        }
        """
        summary = self.get_portfolio_summary()
        port_return = summary.total_return_pct
        real_return = ((1.0 + port_return) / (1.0 + inflation_rate)) - 1.0

        return {
            "portfolio_return_pct": port_return,
            "inflation_rate": inflation_rate,
            "real_return": real_return,
            "beating_inflation": real_return > 0.0,
        }
