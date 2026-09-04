from decimal import Decimal
from typing import Any

from src.core.models import AllocationTarget, AssetType, ModelPortfolio, TradeAction
from src.portfolio.models import PortfolioSummary, RebalanceOrder


class Rebalancer:
    """Detects allocation drift and generates rebalance orders.

    Uses a two-level asset-class-aware approach:
    - Level 1 (per-ticker): Checks individual target ticker min/max bounds
    - Level 2 (asset-class): Groups holdings by AssetType to determine
      if a non-target ticker belongs to an acceptable asset class

    Supports dynamic ModelPortfolio records alongside backward-compatible PortfolioConfig.
    Enforces Zero-State Drift Invariance: when no targets or active model portfolio exist,
    rebalance operations produce zero drift and zero rebalance orders.
    """

    def __init__(
        self,
        config: Any = None,
        model_portfolio: ModelPortfolio | None = None,
    ):
        self._config = config
        self._model_portfolio = model_portfolio

    @property
    def _drift_threshold(self) -> float:
        if self._model_portfolio is not None:
            return float(self._model_portfolio.rebalance_drift_threshold)
        if self._config is not None and hasattr(
            self._config, "rebalance_drift_threshold"
        ):
            return float(self._config.rebalance_drift_threshold)
        return 0.05

    @property
    def _targets(self) -> dict[str, AllocationTarget]:
        if self._model_portfolio is not None and self._model_portfolio.asset_weights:
            from src.core.taxonomy import TaxonomyRegistry

            targets: dict[str, AllocationTarget] = {}
            for code, data in self._model_portfolio.asset_weights.items():
                target_weight = float(data.get("target_weight", 0.0))
                min_weight = float(
                    data.get(
                        "min_weight", max(0.0, target_weight - self._drift_threshold)
                    )
                )
                max_weight = float(
                    data.get(
                        "max_weight", min(1.0, target_weight + self._drift_threshold)
                    )
                )
                atype_raw = data.get("asset_type")
                if atype_raw:
                    try:
                        asset_type = AssetType(atype_raw)
                    except ValueError:
                        asset_type = TaxonomyRegistry.classify(code)
                else:
                    asset_type = TaxonomyRegistry.classify(code)

                targets[code] = AllocationTarget(
                    asset_code=code,
                    asset_type=asset_type,
                    target_weight=target_weight,
                    min_weight=min_weight,
                    max_weight=max_weight,
                    buy_valor_days=int(data.get("buy_valor_days", 0)),
                    sell_valor_days=int(data.get("sell_valor_days", 0)),
                    stopaj_rate=Decimal(str(data.get("stopaj_rate", "0.0"))),
                )
            return targets

        if (
            self._config is not None
            and hasattr(self._config, "targets")
            and self._config.targets
        ):
            return {t.asset_code: t for t in self._config.targets}

        return {}

    # ── Asset-Class Intelligence ──────────────────────────────────────

    def _build_type_map(
        self,
        effective_allocation: dict[str, float],
        summary: PortfolioSummary | None = None,
    ) -> dict[str, AssetType]:
        """Build asset_code -> AssetType map using authoritative sources.

        Priority order:
        1. AllocationTarget.asset_type (targets — most authoritative for target tickers)
        2. PortfolioSummary.holdings.asset_type (runtime — for non-target tickers)
        3. TaxonomyRegistry.classify() (fallback — for unknown tickers)
        """
        type_map: dict[str, AssetType] = {}
        # 1. From target allocation (authoritative)
        for t in self._targets.values():
            type_map[t.asset_code] = t.asset_type
        # 2. From portfolio summary holdings
        if summary is not None and hasattr(summary, "holdings"):
            for h in summary.holdings:
                if h.asset_code not in type_map:
                    type_map[h.asset_code] = h.asset_type
        # 3. Taxonomy fallback for anything still unknown
        from src.core.taxonomy import TaxonomyRegistry

        for code in effective_allocation:
            if code not in type_map:
                type_map[code] = TaxonomyRegistry.classify(code)
        return type_map

    def get_class_targets(self) -> dict[AssetType, dict[str, Any]]:
        """Public alias for _get_class_targets."""
        return self._get_class_targets()

    def get_class_allocation(self, summary: PortfolioSummary) -> dict[AssetType, float]:
        """Calculates actual weight allocated per asset class."""
        eff_alloc = self.get_effective_allocation(summary)
        type_map = self._build_type_map(eff_alloc, summary)
        grouped = self._group_by_class(eff_alloc, type_map)
        return {atype: data.get("total", 0.0) for atype, data in grouped.items()}

    def _get_class_targets(self) -> dict[AssetType, dict[str, Any]]:
        """Aggregate per-ticker targets into asset-class-level targets.

        Returns a dict keyed by AssetType with aggregated target/min/max
        weights and a list of preferred AllocationTarget tickers.
        """
        classes: dict[AssetType, dict[str, Any]] = {}
        for t in self._targets.values():
            if t.asset_type not in classes:
                classes[t.asset_type] = {
                    "target_weight": 0.0,
                    "min_weight": 0.0,
                    "max_weight": 0.0,
                    "preferred_tickers": [],
                }
            ct = classes[t.asset_type]
            ct["target_weight"] += t.target_weight
            ct["min_weight"] += t.min_weight
            ct["max_weight"] += t.max_weight
            ct["preferred_tickers"].append(t)
        return classes

    def _group_by_class(
        self, effective_allocation: dict[str, float], type_map: dict[str, AssetType]
    ) -> dict[AssetType, dict[str, Any]]:
        """Group actual holdings by asset class.

        Returns a dict keyed by AssetType with total weight and
        a list of (asset_code, weight, is_preferred) tuples.
        """
        classes: dict[AssetType, dict[str, Any]] = {}
        for code, weight in effective_allocation.items():
            atype = type_map.get(code, AssetType.TEFAS_FUND)
            if atype not in classes:
                classes[atype] = {"total": 0.0, "holdings": []}
            classes[atype]["total"] += weight
            is_preferred = code in self._targets
            classes[atype]["holdings"].append((code, weight, is_preferred))
        return classes

    # ── Core Rebalancing Logic ────────────────────────────────────────

    def get_effective_allocation(
        self, summary: PortfolioSummary | dict[str, float]
    ) -> dict[str, float]:
        """Calculates effective allocation, grouping IPOs into IPO_FUND and ignoring CASH."""
        if isinstance(summary, dict):
            return summary
        effective: dict[str, float] = {}
        for h in summary.holdings:
            # Skip CASH or DEPOSIT
            if (
                h.asset_type in (AssetType.CASH, AssetType.DEPOSIT)
                or h.asset_code == "CASH"
            ):
                continue

            if h.asset_type == AssetType.IPO:
                effective["IPO_FUND"] = effective.get("IPO_FUND", 0.0) + h.weight
            else:
                effective[h.asset_code] = effective.get(h.asset_code, 0.0) + h.weight
        return effective

    def check_drift(
        self, summary: PortfolioSummary | dict[str, float]
    ) -> dict[str, float]:
        """Check how far each asset's weight has drifted from target."""
        if not self._targets:
            return {}
        effective_allocation = self.get_effective_allocation(summary)
        drifts = {}
        for asset_code, target in self._targets.items():
            current_weight = effective_allocation.get(asset_code, 0.0)
            drifts[asset_code] = current_weight - target.target_weight

        for asset_code, weight in effective_allocation.items():
            if asset_code not in self._targets:
                drifts[asset_code] = weight

        return drifts

    def needs_rebalance(self, summary: PortfolioSummary | dict[str, float]) -> bool:
        """Returns True if any asset has drifted beyond threshold."""
        if not self._targets:
            return False
        drifts = self.check_drift(summary)
        return any(abs(drift) >= self._drift_threshold for drift in drifts.values())

    NON_TRADABLE_TARGETS: set[str] = {"IPO_FUND", "CASH"}

    def generate_rebalance_orders(
        self,
        summary: PortfolioSummary | dict[str, float],
        total_value: Decimal = Decimal("0"),
    ) -> list[RebalanceOrder]:
        """Generate specific buy/sell orders to rebalance to targets.

        Zero-State Drift Invariance: When no targets are configured, returns [].
        """
        if not self._targets:
            return []
        effective_allocation = self.get_effective_allocation(summary)
        raw_tot = getattr(summary, "total_value", total_value)
        tot_val = Decimal(str(raw_tot)) if raw_tot is not None else Decimal("0")
        orders: list[RebalanceOrder] = []

        # Build class-level intelligence
        raw_summary = summary if not isinstance(summary, dict) else None
        type_map = self._build_type_map(effective_allocation, raw_summary)
        class_targets = self._get_class_targets()
        class_actual = self._group_by_class(effective_allocation, type_map)

        # ── Phase 1: Per-ticker target rebalancing ──
        # Backward compatible with class-level buy guard
        for asset_code, target in self._targets.items():
            current_weight = effective_allocation.get(asset_code, 0.0)
            if current_weight < target.min_weight or current_weight > target.max_weight:
                target_value = tot_val * Decimal(str(target.target_weight))
                current_value = tot_val * Decimal(str(current_weight))

                if current_value > target_value:
                    # SELL: individual ticker overweight
                    # Skip synthetic/virtual envelopes (e.g. IPO_FUND is not an executable ticker)
                    if (
                        asset_code in self.NON_TRADABLE_TARGETS
                        or target.asset_type == AssetType.IPO
                    ):
                        continue

                    amount = current_value - target_value
                    orders.append(
                        RebalanceOrder(
                            asset_code=asset_code,
                            action=TradeAction.SELL,
                            amount=amount,
                            current_weight=current_weight,
                            target_weight=target.target_weight,
                            reason=f"Weight {current_weight:.2%} exceeds max {target.max_weight:.2%}",
                        )
                    )
                elif current_value < target_value:
                    # BUY: Skip synthetic/event-driven targets (e.g. IPO_FUND / AssetType.IPO)
                    # Deficit in IPO envelope represents available capacity for primary market applications,
                    # not secondary market rebalancing orders.
                    if (
                        asset_code in self.NON_TRADABLE_TARGETS
                        or target.asset_type == AssetType.IPO
                    ):
                        continue

                    # BUY: but only if asset class total is not already above class max
                    ct = class_targets.get(target.asset_type, {})
                    class_weight = class_actual.get(target.asset_type, {}).get(
                        "total", 0.0
                    )
                    class_max = ct.get("max_weight", 1.0)

                    if class_weight <= class_max:
                        amount = target_value - current_value
                        orders.append(
                            RebalanceOrder(
                                asset_code=asset_code,
                                action=TradeAction.BUY,
                                amount=amount,
                                current_weight=current_weight,
                                target_weight=target.target_weight,
                                reason=f"Weight {current_weight:.2%} below min {target.min_weight:.2%}",
                            )
                        )

        # ── Phase 2: Non-target assets — check asset TYPE, not ticker ──
        for asset_code, weight in effective_allocation.items():
            if (
                asset_code not in self._targets
                and asset_code not in self.NON_TRADABLE_TARGETS
                and weight > 0
            ):
                asset_type = type_map.get(asset_code, AssetType.TEFAS_FUND)
                if asset_type in class_targets:
                    # Asset type is targeted — acceptable holding, skip
                    continue
                else:
                    # Asset type genuinely not in allocation
                    current_value = tot_val * Decimal(str(weight))
                    orders.append(
                        RebalanceOrder(
                            asset_code=asset_code,
                            action=TradeAction.SELL,
                            amount=current_value,
                            current_weight=weight,
                            target_weight=0.0,
                            reason=f"Asset type {asset_type.value} not in target allocation",
                        )
                    )

        return orders
