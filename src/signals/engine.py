import hashlib
import json
import logging
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from src.core.models import (
    AssetTaxonomy,
    AssetType,
    KAPDisclosure,
    MarketRegime,
    Signal,
    SignalType,
    TradeAction,
)
from src.core.ports import StoragePort
from src.core.taxonomy import TaxonomyRegistry
from src.signals.models import SignalContext
from src.signals.protocols import IRule
from src.signals.rules import check_ipo_alert, check_kap_alert

logger = logging.getLogger(__name__)


DEFAULT_CONFLUENCE_WEIGHTS: dict[SignalType, float] = {
    SignalType.HIGH_VOLATILITY: 2.0,
    SignalType.STOP_LOSS: 2.0,
    SignalType.TIME_EXIT: 1.5,
    SignalType.DIP_BUY: 1.5,
    SignalType.PROFIT_TAKE: 1.5,
    SignalType.RSI: 1.0,
    SignalType.SMA_CROSSOVER: 1.0,
    SignalType.MACD_CROSSOVER: 1.0,
    SignalType.BOLLINGER_BAND: 1.0,
    SignalType.RATE_CUT: 0.8,
    SignalType.IPO_ALERT: 0.8,
    SignalType.KAP_ALERT: 1.2,
    SignalType.CEILING_BREAK: 1.5,
    SignalType.MONEY_FLOW: 1.2,
    SignalType.FUNDAMENTAL_VALUE: 1.2,
}


class SignalEngine:
    """Orchestrates signal generation from all rule sources."""

    def __init__(
        self,
        rules: list[IRule] | Any,
        storage: StoragePort,
        cooldown_days: int = 5,
        signal_ttl_days: int = 5,
        confluence_weights: dict[SignalType, float] | None = None,
        profile_provider: Any = None,
    ):
        # Support receiving either a StrategyRules factory or a pre-built list of IRule instances
        from src.signals.rules import StrategyRules

        if isinstance(rules, StrategyRules):
            self._strategy_rules: Any = rules
            self._rules = rules.get_rules()
        else:
            self._strategy_rules = None
            self._rules = rules
        self._storage = storage
        self.cooldown_days = cooldown_days
        self.signal_ttl_days = signal_ttl_days
        self.confluence_weights = (
            confluence_weights
            if confluence_weights is not None
            else DEFAULT_CONFLUENCE_WEIGHTS
        )
        self._profile_provider = profile_provider

    def get_rules_for_taxonomy(self, taxonomy: Any) -> Any:
        """Returns StrategyRules populated with active profile parameters for taxonomy."""
        from src.signals.rules import StrategyRules

        base_rules = self._strategy_rules or StrategyRules()
        if self._profile_provider is None:
            return base_rules

        profile = self._profile_provider.get_profile_for_taxonomy(taxonomy)
        if not profile or not profile.params:
            return base_rules

        p = profile.params
        return StrategyRules(
            rsi_oversold=int(p.get("rsi_oversold", base_rules.rsi_oversold)),
            dip_buy_atr_multiplier=float(
                p.get("dip_buy_atr_multiplier", base_rules.dip_buy_atr_multiplier)
            ),
            profit_take_atr_multiplier=float(
                p.get(
                    "profit_take_atr_multiplier",
                    base_rules.profit_take_atr_multiplier,
                )
            ),
            profit_take_ratio=float(
                p.get("profit_take_ratio", base_rules.profit_take_ratio)
            ),
            trailing_stop_atr_multiplier=float(
                p.get(
                    "trailing_stop_atr_multiplier",
                    base_rules.trailing_stop_atr_multiplier,
                )
            ),
            sma_short=int(
                p.get("sma_short", p.get("sma_short_period", base_rules.sma_short))
            ),
            sma_long=int(
                p.get("sma_long", p.get("sma_long_period", base_rules.sma_long))
            ),
            cooldown_days=int(p.get("cooldown_days", base_rules.cooldown_days)),
        )

    @staticmethod
    def compute_parameter_hash(params: dict[str, Any] | None) -> str:
        """Computes deterministic canonical SHA-256 hash over rules parameter dictionary."""
        if not params:
            return ""
        sanitized = {}
        for k, v in params.items():
            if isinstance(v, Decimal):
                sanitized[str(k)] = float(v)
            elif hasattr(v, "value"):
                sanitized[str(k)] = v.value
            else:
                sanitized[str(k)] = v
        payload = json.dumps(sanitized, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    @staticmethod
    def resolve_asset_taxonomy(
        asset_code: str, asset_type: AssetType | None = None
    ) -> AssetTaxonomy:
        """Map asset code to AssetTaxonomy enum via TaxonomyRegistry."""
        if asset_type is None:
            asset_type = TaxonomyRegistry.classify(asset_code)

        if asset_type in (AssetType.EQUITY, AssetType.IPO):
            return AssetTaxonomy.BIST_EQUITY
        elif asset_type == AssetType.MONEY_MARKET:
            return AssetTaxonomy.TEFAS_MONEY_MARKET
        elif asset_type == AssetType.GOLD:
            return AssetTaxonomy.COMMODITY_METALS
        elif asset_type == AssetType.TEFAS_FUND:
            return AssetTaxonomy.TEFAS_VARIABLE
        else:
            return AssetTaxonomy.DEFENSIVE_MACRO

    def _is_in_cooldown(
        self, sig: Signal, ctx: SignalContext, cooldown_days: int | None = None
    ) -> bool:
        # Emergency signals (STOP_LOSS, HIGH_VOLATILITY) are exempt from cooldown
        if getattr(sig, "is_emergency", False) or sig.signal_type in (
            SignalType.STOP_LOSS,
            SignalType.HIGH_VOLATILITY,
        ):
            return False

        effective_cooldown = (
            cooldown_days if cooldown_days is not None else self.cooldown_days
        )
        if effective_cooldown <= 0:
            return False

        current_dt = ctx.price_history[-1].date if ctx.price_history else sig.created_at
        current_date = (
            current_dt.date()
            if hasattr(current_dt, "date") and callable(current_dt.date)
            else current_dt
        )

        last_dt = self._storage.get_latest_signal_date(sig.asset_code, sig.action.value)
        if last_dt is None:
            return False

        last_date = (
            last_dt.date()
            if hasattr(last_dt, "date") and callable(last_dt.date)
            else last_dt
        )
        days_diff = (current_date - last_date).days
        return 0 <= days_diff < effective_cooldown

    def evaluate(
        self,
        contexts: list[SignalContext],
        market_regime: MarketRegime | None = None,
        as_of_date: Any | None = None,
    ) -> list[Signal]:
        """Run all rules against all asset contexts using dynamically hydrated active profiles."""
        effective_date = as_of_date
        if effective_date is None and contexts:
            for ctx in contexts:
                if ctx.price_history:
                    last_p = ctx.price_history[-1].date
                    effective_date = (
                        last_p.date()
                        if hasattr(last_p, "date") and callable(last_p.date)
                        else last_p
                    )
                    if isinstance(effective_date, datetime):
                        effective_date = effective_date.date()
                    break

        new_signals = []
        active_signals = self.get_active_signals(as_of_date=effective_date)

        # Build set of (asset_code, signal_type) for currently active signals
        active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}

        for ctx in contexts:
            if self._profile_provider is not None:
                tax = self.resolve_asset_taxonomy(
                    ctx.asset_code, getattr(ctx, "asset_type", None)
                )
                strat_rules = self.get_rules_for_taxonomy(tax)
                effective_rules = (
                    strat_rules.get_rules()
                    if hasattr(strat_rules, "get_rules")
                    else self._rules
                )
                active_profile = self._profile_provider.get_profile_for_taxonomy(tax)
                strat_profile_id = active_profile.id if active_profile else None
                effective_cooldown = getattr(
                    strat_rules, "cooldown_days", self.cooldown_days
                )
            else:
                effective_rules = self._rules
                strat_profile_id = None
                active_profile = None
                strat_rules = self._strategy_rules
                effective_cooldown = self.cooldown_days

            # Check if asset currently has an active HIGH_VOLATILITY signal
            has_active_high_vol = any(
                s.asset_code == ctx.asset_code
                and s.signal_type == SignalType.HIGH_VOLATILITY
                for s in active_signals
            )

            # Two-pass rule evaluation: Pass 1 evaluates emergency / circuit breaker rules first
            same_bar_high_vol = False
            candidates = []

            for rule in effective_rules:
                if rule is not None and (
                    getattr(rule, "is_emergency", False)
                    or getattr(getattr(rule, "__class__", None), "__name__", "")
                    == "VolatilityRule"
                ):
                    sig = rule.evaluate(ctx)
                    if sig is not None:
                        candidates.append(sig)
                        if sig.signal_type == SignalType.HIGH_VOLATILITY:
                            same_bar_high_vol = True

            effective_high_vol = has_active_high_vol or same_bar_high_vol

            # Pass 2: Evaluate remaining standard entry rules
            for rule in effective_rules:
                if rule is not None and (
                    getattr(rule, "is_emergency", False)
                    or getattr(getattr(rule, "__class__", None), "__name__", "")
                    == "VolatilityRule"
                ):
                    continue
                if (
                    getattr(rule, "suppress_on_high_volatility", False)
                    and effective_high_vol
                ):
                    continue
                sig = rule.evaluate(ctx)
                if sig is not None:
                    candidates.append(sig)

            valid_candidates = [
                sig
                for sig in candidates
                if sig is not None
                and (sig.asset_code, sig.signal_type) not in active_pairs
                and not self._is_in_cooldown(sig, ctx, cooldown_days=effective_cooldown)
            ]
            if valid_candidates:
                buy_signals = [
                    s for s in valid_candidates if s.action == TradeAction.BUY
                ]
                sell_signals = [
                    s for s in valid_candidates if s.action == TradeAction.SELL
                ]

                # If emergency SELL exists (StopLoss/Volatility), suppress conflicting BUY
                if sell_signals and any(
                    s.signal_type in (SignalType.STOP_LOSS, SignalType.HIGH_VOLATILITY)
                    for s in sell_signals
                ):
                    buy_signals = []

                for group in (buy_signals, sell_signals):
                    if not group:
                        continue

                    group.sort(
                        key=lambda s: (
                            s.signal_type
                            in (SignalType.HIGH_VOLATILITY, SignalType.STOP_LOSS),
                            s.confidence,
                        ),
                        reverse=True,
                    )
                    best_sig = group[0]

                    # Confluence calculation: Base confidence + weighted boost for confirming signals
                    base_confidence = float(best_sig.confidence)
                    boost = 0.0
                    messages = []

                    for s in group:
                        w = self.confluence_weights.get(s.signal_type, 1.0)
                        messages.append(f"[{s.signal_type.name}] {s.message}")
                        if s is not best_sig:
                            boost += w * 5.0

                    final_confidence = min(100, int(base_confidence + boost))

                    sig_dt = (
                        datetime.combine(
                            ctx.price_history[-1].date, datetime.min.time(), tzinfo=UTC
                        )
                        if ctx.price_history
                        else datetime.now(UTC)
                    )

                    # Compute parameter hash and trigger metrics snapshot
                    params_to_hash: dict[str, Any] = {}
                    if active_profile is not None and getattr(
                        active_profile, "params", None
                    ):
                        params_to_hash = active_profile.params
                    elif strat_rules is not None:
                        params_to_hash = {
                            "rsi_oversold": getattr(strat_rules, "rsi_oversold", 30),
                            "dip_buy_atr_multiplier": getattr(
                                strat_rules, "dip_buy_atr_multiplier", 1.5
                            ),
                            "profit_take_atr_multiplier": getattr(
                                strat_rules, "profit_take_atr_multiplier", 2.0
                            ),
                            "profit_take_ratio": getattr(
                                strat_rules, "profit_take_ratio", 0.5
                            ),
                            "trailing_stop_atr_multiplier": getattr(
                                strat_rules, "trailing_stop_atr_multiplier", 2.0
                            ),
                            "sma_short": getattr(strat_rules, "sma_short", 20),
                            "sma_long": getattr(strat_rules, "sma_long", 50),
                            "cooldown_days": getattr(strat_rules, "cooldown_days", 5),
                        }

                    param_hash = self.compute_parameter_hash(params_to_hash)
                    trigger_metrics: dict[str, float] = {
                        "close_price": float(ctx.current_price),
                        "drawdown": float(getattr(ctx, "portfolio_drawdown", 0.0)),
                    }
                    if hasattr(ctx, "_indicator_cache") and isinstance(
                        ctx._indicator_cache, dict
                    ):
                        for k, v in ctx._indicator_cache.items():
                            if isinstance(v, (int, float)):
                                trigger_metrics[k] = float(v)

                    confluenced_signal = Signal(
                        signal_type=best_sig.signal_type,
                        asset_code=ctx.asset_code,
                        action=best_sig.action,
                        confidence=final_confidence,
                        message="Confluence: " + " | ".join(messages),
                        created_at=sig_dt,
                        is_active=True,
                        id=str(uuid.uuid4()),
                        strategy_profile_id=strat_profile_id,
                        parameter_hash=param_hash,
                        trigger_metrics=trigger_metrics,
                    )

                    new_signals.append(confluenced_signal)
                    active_pairs.add(
                        (confluenced_signal.asset_code, confluenced_signal.signal_type)
                    )
        # Save new signals to storage with optimistic model concurrency verification
        for sig in new_signals:
            if self._profile_provider is not None and sig.strategy_profile_id:
                tax = self.resolve_asset_taxonomy(sig.asset_code)
                current_active = self._profile_provider.get_profile_for_taxonomy(tax)
                if (
                    current_active is not None
                    and current_active.id != sig.strategy_profile_id
                    and sig.signal_type
                    not in (SignalType.STOP_LOSS, SignalType.HIGH_VOLATILITY)
                ):
                    logger.warning(
                        f"[STALE_MODEL_WRITE_SUPPRESSED] Signal for {sig.asset_code} "
                        f"with profile {sig.strategy_profile_id} was suppressed because "
                        f"active profile is now {current_active.id}."
                    )
                    continue

            self._deactivate_conflicting_signals(sig.asset_code, sig.action)
            self._storage.save_signal(sig)

        return new_signals

    def evaluate_taxonomy(
        self,
        taxonomy: AssetTaxonomy,
        contexts: list[SignalContext],
        market_regime: MarketRegime | None = None,
        as_of_date: Any | None = None,
    ) -> list[Signal]:
        """Evaluate signals exclusively for asset contexts belonging to a specific taxonomy cluster."""
        filtered_contexts = [
            ctx
            for ctx in contexts
            if self.resolve_asset_taxonomy(
                ctx.asset_code, getattr(ctx, "asset_type", None)
            )
            == taxonomy
        ]
        return self.evaluate(
            contexts=filtered_contexts,
            market_regime=market_regime,
            as_of_date=as_of_date,
        )

    def _deactivate_conflicting_signals(
        self, asset_code: str, action: TradeAction
    ) -> None:
        """Deactivate opposing active signals for the given asset."""
        opposing_action = (
            TradeAction.SELL if action == TradeAction.BUY else TradeAction.BUY
        )
        active_signals = self.get_active_signals()

        for sig in active_signals:
            if (
                sig.asset_code == asset_code
                and sig.action == opposing_action
                and sig.id is not None
            ):
                self.deactivate_signal(sig.id)

    def evaluate_ipos(
        self,
        active_ipos: list[dict[Any, Any]],
        market_regime: MarketRegime | None = None,
    ) -> list[Signal]:
        """Evaluate upcoming IPOs for alerts with market regime gating."""
        if market_regime is None:
            market_regime = self.evaluate_market_regime()

        new_signals = []
        active_signals = self.get_active_signals()

        # Deactivate any IPO_ALERT signals that are no longer active
        active_ipo_asset_codes = {
            ipo["asset_code"] for ipo in active_ipos if ipo.get("status") == "ACTIVE"
        }
        for sig in active_signals:
            if (
                sig.signal_type == SignalType.IPO_ALERT
                and sig.asset_code not in active_ipo_asset_codes
                and sig.id is not None
            ):
                self.deactivate_signal(sig.id)

        # Re-fetch active signals after potentially deactivating some
        active_signals = self.get_active_signals()
        active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}

        candidates = check_ipo_alert(active_ipos, market_regime=market_regime)
        for sig in candidates:
            if (sig.asset_code, sig.signal_type) not in active_pairs:
                new_signals.append(sig)
                active_pairs.add((sig.asset_code, sig.signal_type))

        for sig in new_signals:
            self._deactivate_conflicting_signals(sig.asset_code, sig.action)
            self._storage.save_signal(sig)

        return new_signals

    def deactivate_signal(self, signal_id: str) -> None:
        """Mark a signal as inactive (acted upon or dismissed)."""
        signal = self._storage.get_signal(signal_id)
        if signal:
            signal.is_active = False
            self._storage.save_signal(signal)

    def get_active_signals(
        self, as_of_date: Any | None = None, max_age_days: int | None = None
    ) -> list[Signal]:
        """Get all currently active signals, expiring signals older than TTL."""
        if not getattr(self._storage, "get_signals", None):
            return []

        raw_signals = self._storage.get_signals(active_only=True)
        ttl = max_age_days if max_age_days is not None else self.signal_ttl_days
        if ttl <= 0 or not raw_signals:
            return raw_signals

        target_date: date = as_of_date or datetime.now(UTC).date()
        valid_active: list[Signal] = []

        for s in raw_signals:
            # Model Governance: If profile provider exists, verify signal matches active profile for taxonomy
            if self._profile_provider is not None and s.signal_type not in (
                SignalType.STOP_LOSS,
                SignalType.HIGH_VOLATILITY,
            ):
                tax = self.resolve_asset_taxonomy(s.asset_code)
                active_profile = self._profile_provider.get_profile_for_taxonomy(tax)
                if active_profile is not None:
                    if s.strategy_profile_id != active_profile.id:
                        s.is_active = False
                        if s.id:
                            try:
                                self.deactivate_signal(s.id)
                            except Exception:
                                pass
                        continue

            s_dt = s.created_at
            s_date = (
                s_dt.date() if hasattr(s_dt, "date") and callable(s_dt.date) else s_dt
            )
            if isinstance(s_date, datetime):
                s_date = s_date.date()

            # Point-in-time TTL check: only expire if target_date >= s_date and days_old > ttl
            if isinstance(s_date, date) and target_date >= s_date:
                days_old = (target_date - s_date).days
                if days_old > ttl:
                    s.is_active = False
                    if s.id:
                        try:
                            self.deactivate_signal(s.id)
                        except Exception:
                            pass
                    continue
            valid_active.append(s)

        return valid_active

    def evaluate_market_regime(self) -> MarketRegime:
        """Determine the current market regime based on active macro and trend signals."""
        active_signals = self.get_active_signals()

        has_high_volatility = any(
            s.signal_type == SignalType.HIGH_VOLATILITY for s in active_signals
        )
        has_rate_cut = any(s.signal_type == SignalType.RATE_CUT for s in active_signals)
        has_golden_cross = any(
            s.signal_type == SignalType.SMA_CROSSOVER and s.action == TradeAction.BUY
            for s in active_signals
        )
        has_death_cross = any(
            s.signal_type == SignalType.SMA_CROSSOVER and s.action == TradeAction.SELL
            for s in active_signals
        )

        # Volatility Override (Circuit Breaker)
        if has_high_volatility:
            return MarketRegime.BEAR

        # Bull Market: Rate cuts provide liquidity, or strong upward momentum across assets
        if has_rate_cut or has_golden_cross:
            return MarketRegime.BULL

        # Bear Market: Strong downward momentum
        if has_death_cross:
            return MarketRegime.BEAR

        return MarketRegime.NEUTRAL

    def evaluate_kap_disclosures(
        self,
        raw_disclosures: list[dict[Any, Any]],
        adapter: Any,
        analyzer: Any,
        watched_tickers: list[str],
    ) -> list[Signal]:
        """Process raw KAP disclosures, fetch bodies, run analysis, and produce signals."""
        new_signals = []
        watched = {t.strip().upper() for t in watched_tickers if t.strip()}

        active_signals = self.get_active_signals()
        active_pairs = {(s.asset_code, s.signal_type) for s in active_signals}

        for d in raw_disclosures:
            try:
                stock_codes_raw = d.get("stockCodes") or ""
                stock_codes = [
                    c.strip().upper() for c in stock_codes_raw.split(",") if c.strip()
                ]

                matched_tickers = [t for t in stock_codes if t in watched]
                if not matched_tickers:
                    continue

                idx = int(d["disclosureIndex"])

                if self._storage.has_kap_disclosure(idx):
                    continue

                # It's a new match! Fetch body
                body_text = adapter.fetch_disclosure_body(idx)
                if not body_text:
                    continue

                # Analyze using Gemini/LLM
                company_name = d.get("kapTitle") or d.get("memberTitle") or ""
                subject = d.get("subject") or ""
                summary = d.get("summary") or ""

                analysis = analyzer.analyze_disclosure(
                    company_name=company_name,
                    stock_code=matched_tickers[0],
                    subject=subject,
                    summary=summary,
                    body_text=body_text,
                )

                if not analysis:
                    continue

                publish_date_str = d.get("publishDate") or ""
                try:
                    if " " in publish_date_str:
                        pub_dt = datetime.strptime(
                            publish_date_str, "%d.%m.%Y %H:%M:%S"
                        )
                    else:
                        pub_dt = datetime.fromisoformat(publish_date_str)
                except Exception:
                    pub_dt = datetime.now()

                disc = KAPDisclosure(
                    id=str(uuid.uuid4())[:12],
                    disclosure_index=idx,
                    stock_code=matched_tickers[0],
                    company_name=company_name,
                    subject=subject,
                    summary=summary,
                    publish_date=pub_dt,
                    disclosure_class=d.get("disclosureClass") or "ODA",
                    event_type=analysis.get("event_type") or "DIGER",
                    sentiment=analysis.get("sentiment") or "NEUTRAL",
                    impact_score=float(analysis.get("impact_score") or 0.0),
                    summary_tr=analysis.get("summary_tr") or "",
                    urgency=analysis.get("urgency") or "LOW",
                    is_processed=True,
                )

                self._storage.save_kap_disclosure(disc)

                sig = check_kap_alert(disc)
                if sig:
                    if (sig.asset_code, sig.signal_type) not in active_pairs:
                        new_signals.append(sig)  # Return the Signal, not the disclosure
                        active_pairs.add((sig.asset_code, sig.signal_type))
                        self._storage.save_signal(sig)

            except Exception as e:
                logger.error(
                    f"Error processing KAP disclosure {d.get('disclosureIndex')}: {e}"
                )

        return new_signals
