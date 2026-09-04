import logging
from datetime import UTC
from decimal import Decimal
from typing import Any

from src.core.models import TradeAction
from src.core.ports import StoragePort
from src.portfolio.rebalancer import Rebalancer
from src.portfolio.valuator import PortfolioValuator
from src.signals.engine import SignalEngine

logger = logging.getLogger(__name__)


class SignalApplicationService:
    def __init__(
        self,
        engine: SignalEngine,
        storage: StoragePort,
        valuator: PortfolioValuator,
        rebalancer: Rebalancer,
    ):
        self.engine = engine
        self.storage = storage
        self.valuator = valuator
        self.rebalancer = rebalancer

    def get_trading_signals_and_rebalance_orders(
        self,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """
        Coordinates the fetching, grouping, deduplication of signals,
        and generation of rebalancing orders.
        """
        # 1. Trading Strategy Signals (Rules-based & MACRO)
        signals = self.engine.get_active_signals()

        summary = self.valuator.get_portfolio_summary()
        total_value = summary.total_value

        holdings_map = {h.asset_code: h for h in summary.holdings}
        grouped_signals: dict[tuple[str, str], list[Any]] = {}
        for s in signals:
            if s.action == TradeAction.SELL and s.asset_code not in holdings_map:
                # Skip active SELL signals for assets not currently held in portfolio
                continue
            key = (s.asset_code, s.action.value)
            if key not in grouped_signals:
                grouped_signals[key] = []
            grouped_signals[key].append(s)

        deduped = []
        for key, group in grouped_signals.items():
            best_sig = sorted(
                group,
                key=lambda x: (
                    int(x.confidence)
                    if hasattr(x, "confidence")
                    and x.confidence is not None
                    and str(x.confidence).lstrip("-").isdigit()
                    else 0
                ),
                reverse=True,
            )[0]
            # Pure in-memory deduplication (no DB deletion during GET retrieval)
            deduped.append(best_sig)

        signals = sorted(deduped, key=lambda x: x.created_at, reverse=True)
        trading_results = []
        from typing import cast

        from src.core.models import AssetType
        from src.core.taxonomy import TaxonomyRegistry

        for s in signals:
            reasons = []
            if s.message.startswith("Confluence: "):
                raw = s.message[len("Confluence: ") :]
                reasons = [part.strip() for part in raw.split(" | ") if part.strip()]

            sig_conf = (
                int(s.confidence)
                if s.confidence is not None and str(s.confidence).lstrip("-").isdigit()
                else 50
            )
            item: dict[str, Any] = {
                "id": s.id,
                "signal_type": s.signal_type.value,
                "asset_code": s.asset_code,
                "action": s.action.value,
                "confidence": sig_conf,
                "message": s.message,
                "created_at": s.created_at.isoformat(),
                "is_active": s.is_active,
                "strategy_profile_id": s.strategy_profile_id,
                "parameter_hash": getattr(s, "parameter_hash", None),
                "trigger_metrics": getattr(s, "trigger_metrics", None),
                "details": {"reasons": reasons},
            }

            tax = TaxonomyRegistry.get(s.asset_code)
            item["details"]["buy_valor_days"] = tax.valor_buy_days
            item["details"]["sell_valor_days"] = tax.valor_sell_days
            item["details"]["stopaj_rate"] = float(tax.stopaj_rate)

            price = Decimal("0")
            _mkt = cast(Any, self.valuator._market)
            if tax.asset_type in (AssetType.EQUITY, AssetType.IPO):
                try:
                    raw_p = _mkt.get_stock_price(s.asset_code)
                    price = Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                except Exception:
                    price = Decimal("0")
                if price == Decimal("0") and tax.asset_type == AssetType.IPO:
                    try:
                        raw_p = self.valuator._market.get_fund_price(s.asset_code)
                        price = (
                            Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                        )
                    except Exception:
                        price = Decimal("0")
            else:
                try:
                    raw_p = self.valuator._market.get_fund_price(s.asset_code)
                    price = Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                except Exception:
                    price = Decimal("0")
                if price == Decimal("0"):
                    try:
                        raw_p = _mkt.get_stock_price(s.asset_code)
                        price = (
                            Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                        )
                    except Exception:
                        price = Decimal("0")
            if price > Decimal("0"):
                item["details"]["nav_price"] = float(price)

            if s.asset_code in holdings_map:
                h = holdings_map[s.asset_code]
                item["details"]["holding_qty"] = float(h.quantity)
                item["details"]["holding_value"] = float(h.current_value)
                item["details"]["holding_weight"] = (
                    float(h.weight * 100) if h.weight else 0.0
                )
                if "nav_price" not in item["details"]:
                    item["details"]["nav_price"] = float(h.current_price)
            else:
                item["details"]["holding_qty"] = 0
                item["details"]["holding_value"] = 0.0
                item["details"]["holding_weight"] = 0.0

            if s.action == TradeAction.SELL and s.asset_code in holdings_map:
                qty = holdings_map[s.asset_code].quantity
                price_h = holdings_map[s.asset_code].current_price
                item["details"]["suggested_qty"] = float(qty)
                item["details"]["suggested_amount"] = float(qty * price_h)
            elif s.action == TradeAction.BUY:
                cash = self.storage.get_cash_balance()
                if cash > Decimal("1000"):
                    alloc = cash * Decimal(str(sig_conf / 100.0))
                    item["details"]["suggested_amount"] = float(alloc)
                    nav_p = item["details"].get("nav_price", 0)
                    if nav_p and float(nav_p) > 0:
                        item["details"]["suggested_qty"] = float(
                            alloc / Decimal(str(nav_p))
                        )

            trading_results.append(item)

        # 1.5. Post-process: adjust trading signal confidence based on asset-class allocation state
        active_mp = (
            self.storage.get_active_model_portfolio()
            if hasattr(self.storage, "get_active_model_portfolio")
            else None
        )
        self.rebalancer._model_portfolio = active_mp

        raw_targets = (
            self.rebalancer.get_class_targets()
            if hasattr(self.rebalancer, "get_class_targets")
            else {}
        )
        raw_actual = (
            self.rebalancer.get_class_allocation(summary)
            if hasattr(self.rebalancer, "get_class_allocation")
            else {}
        )

        class_targets = raw_targets if isinstance(raw_targets, dict) else {}
        class_actual = raw_actual if isinstance(raw_actual, dict) else {}

        for item in trading_results:
            asset_type = TaxonomyRegistry.classify(item["asset_code"])
            ct = class_targets.get(asset_type, {})
            actual_weight = float(class_actual.get(asset_type, 0.0))
            class_max = float(ct.get("max_weight", 1.0))
            class_min = float(ct.get("min_weight", 0.0))
            conf = int(item.get("confidence", 50))
            msg = str(item.get("message", ""))

            if item["action"] == "BUY" and actual_weight > class_max:
                conf = max(10, conf - 30)
                msg += f" ⚠️ {asset_type.value} overweight ({actual_weight:.1%} > {class_max:.1%})"
            elif item["action"] == "BUY" and actual_weight < class_min:
                conf = min(100, conf + 20)
                msg += f" 🟢 {asset_type.value} underweight ({actual_weight:.1%} < {class_min:.1%})"
            elif item["action"] == "SELL" and actual_weight > class_max:
                conf = min(100, conf + 20)
                msg += f" 🟢 {asset_type.value} overweight rebalance boost ({actual_weight:.1%} > {class_max:.1%})"
            elif item["action"] == "SELL" and actual_weight < class_min:
                conf = max(10, conf - 30)
                msg += f" ⚠️ {asset_type.value} underweight ({actual_weight:.1%} < {class_min:.1%})"

            item["confidence"] = conf
            item["message"] = msg

        # 2. Portfolio Rebalancing signals
        recent_sold_assets = set()
        for p in self.storage.get_pending_settlements():
            if p["action"] == "SELL":
                recent_sold_assets.add(p["asset_code"])

        from datetime import datetime, timedelta

        three_days_ago = datetime.now(UTC) - timedelta(days=3)
        for t in self.storage.get_trades():
            t_date = t.date
            if t_date.tzinfo is None:
                t_date = t_date.replace(tzinfo=UTC)
            if t.action == TradeAction.SELL and t_date >= three_days_ago:
                recent_sold_assets.add(t.asset_code)

        rebalance_orders = (
            self.rebalancer.generate_rebalance_orders(summary)
            if total_value > 0
            else []
        )
        rebalance_results = []

        for ro in rebalance_orders:
            if ro.asset_code in ("IPO_FUND", "CASH"):
                continue
            if ro.action == TradeAction.BUY and ro.asset_code in recent_sold_assets:
                continue
            alloc_pct = (
                float(summary.allocation.get(ro.asset_code, 0.0))
                if summary.allocation
                else 0.0
            )
            if ro.action == TradeAction.SELL and alloc_pct < 0.05:
                continue

            tax = TaxonomyRegistry.get(ro.asset_code)
            details = {
                "reasons": [
                    ro.notes if hasattr(ro, "notes") else getattr(ro, "reason", "")
                ],
                "buy_valor_days": tax.valor_buy_days,
                "sell_valor_days": tax.valor_sell_days,
                "stopaj_rate": float(tax.stopaj_rate),
                "suggested_amount": float(ro.amount) if hasattr(ro, "amount") else 0.0,
            }
            if hasattr(ro, "quantity") and ro.quantity and float(ro.quantity) > 0:
                details["suggested_qty"] = float(ro.quantity)

            price = Decimal("0")
            _mkt2 = cast(Any, self.valuator._market)
            if tax.asset_type in (AssetType.EQUITY, AssetType.IPO):
                try:
                    raw_p = _mkt2.get_stock_price(ro.asset_code)
                    price = Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                except Exception:
                    price = Decimal("0")
                if price == Decimal("0") and tax.asset_type == AssetType.IPO:
                    try:
                        raw_p = self.valuator._market.get_fund_price(ro.asset_code)
                        price = (
                            Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                        )
                    except Exception:
                        price = Decimal("0")
            else:
                try:
                    raw_p = self.valuator._market.get_fund_price(ro.asset_code)
                    price = Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                except Exception:
                    price = Decimal("0")
                if price == Decimal("0"):
                    try:
                        raw_p = _mkt2.get_stock_price(ro.asset_code)
                        price = (
                            Decimal(str(raw_p)) if raw_p is not None else Decimal("0")
                        )
                    except Exception:
                        price = Decimal("0")
            if price > Decimal("0"):
                details["nav_price"] = float(price)

            if ro.asset_code in holdings_map:
                h = holdings_map[ro.asset_code]
                details["holding_qty"] = float(h.quantity)
                details["holding_value"] = float(h.current_value)
                details["holding_weight"] = float(h.weight * 100) if h.weight else 0.0
                if "nav_price" not in details:
                    details["nav_price"] = float(h.current_price)
            else:
                details["holding_qty"] = 0
                details["holding_value"] = 0.0
                details["holding_weight"] = 0.0

            from datetime import datetime

            rebalance_results.append(
                {
                    "id": f"reb-{ro.asset_code}",
                    "signal_type": "REBALANCE",
                    "asset_code": ro.asset_code,
                    "action": ro.action.value,
                    "confidence": 90,
                    "message": ro.notes
                    if hasattr(ro, "notes")
                    else getattr(ro, "reason", ""),
                    "created_at": datetime.now().isoformat(),
                    "is_active": True,
                    "details": details,
                }
            )

        return trading_results, rebalance_results

    def get_signal_audit_trail(self, signal_id: str) -> dict[str, Any] | None:
        """Fetch audit trail and parameter provenance for a specific signal."""
        sig = self.storage.get_signal(signal_id)
        if sig is None:
            return None
        sig_conf = (
            int(sig.confidence)
            if sig.confidence is not None and str(sig.confidence).lstrip("-").isdigit()
            else 50
        )
        return {
            "signal_id": str(sig.id),
            "asset_code": sig.asset_code,
            "signal_type": sig.signal_type.value,
            "action": sig.action.value,
            "confidence": sig_conf,
            "strategy_profile_id": getattr(sig, "strategy_profile_id", None),
            "parameter_hash": getattr(sig, "parameter_hash", ""),
            "trigger_metrics": getattr(sig, "trigger_metrics", {}),
            "created_at": sig.created_at.isoformat(),
            "is_active": bool(sig.is_active),
        }
