import typing

"""
Medici — Scheduler

Runs scheduled tasks: data fetching, signal evaluation, portfolio snapshots,
and email notifications at configured intervals.

Can be run standalone or integrated with Windows Task Scheduler.
"""

import logging
import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import os
import sys
from zoneinfo import ZoneInfo

from main import CONFIG_PATH, build_app
from src.core.config import load_config
from src.core.models import PriceSnapshot
from src.signals.models import SignalContext

TRT = ZoneInfo("Europe/Istanbul")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("scheduler")


class MediciScheduler:
    """Manages scheduled investment tracking tasks."""

    def __init__(self, components: dict[typing.Any, typing.Any]):
        self._components = components
        self._market: typing.Any = components.get("market_service") or components.get("market")
        self._tracker: typing.Any = components.get("tracker")
        self._valuator: typing.Any = components.get("valuator")
        self._rebalancer: typing.Any = components.get("rebalancer")
        self._signal_engine: typing.Any = components.get("signal_engine")
        self._notification: typing.Any = components.get("notification_service") or components.get(
            "notification"
        )
        self._storage: typing.Any = components.get("storage")
        self._repository: typing.Any = components.get("repository")
        self._config: typing.Any = components.get("config")
        self._shadow_service: typing.Any = components.get("shadow_service")
        self._strategy_repo: typing.Any = components.get("strategy_repository")
        self._kap_adapter: typing.Any = components.get("kap_adapter")
        self._kap_analyzer: typing.Any = components.get("kap_analyzer")
        from src.portfolio.risk_manager import RiskManager

        self._risk_manager: typing.Any = components.get("risk_manager") or RiskManager()

        from src.signals.regime_detector import CompositeRegimeDetector

        self._regime_detector = CompositeRegimeDetector()
        self._sent_alert_keys: set[str] = set()

    def _should_send_alert(self, alert_key: str) -> bool:
        """Deduplicate alert dispatches across job retries."""
        if alert_key in self._sent_alert_keys:
            logger.info(f"Skipping duplicate alert dispatch for key: {alert_key}")
            return False
        self._sent_alert_keys.add(alert_key)
        return True

    def fetch_and_cache_prices(self) -> None:
        """Fetch current market data and cache price snapshots."""
        logger.info("Fetching market data...")
        try:
            summary = self._market.get_market_summary()
            logger.info(f"Market data fetched: {len(summary)} items")

            # Save price snapshots for historical tracking
            now = datetime.now()
            for key, value in summary.items():
                if key not in ("policy_rate", "last_updated"):
                    snapshot = PriceSnapshot(
                        asset_code=str(key),
                        price=value
                        if hasattr(value, "quantize")
                        else __import__("decimal").Decimal(str(value)),
                        timestamp=now,
                    )
                    self._storage.save_price_snapshot(snapshot)

            logger.info("Price snapshots saved.")
        except Exception as e:
            logger.error(f"Failed to fetch market data: {e}")
            if self._should_send_alert(
                f"fetch_prices_failure_{date.today().isoformat()}"
            ):
                try:
                    self._notification.send_system_alert(
                        "Market Data Fetch Failure",
                        f"Failed to fetch market price snapshots: {e}",
                    )
                except Exception as alert_err:
                    logger.error(f"Failed to dispatch alert: {alert_err}")

    def take_portfolio_snapshot(self) -> None:
        """Save a portfolio snapshot for performance tracking."""
        logger.info("Taking portfolio snapshot...")
        try:
            snapshot = self._valuator.get_portfolio_snapshot()
            self._storage.save_portfolio_snapshot(snapshot)
            logger.info(f"Portfolio snapshot: {snapshot.total_value} TL")
        except Exception as e:
            logger.error(f"Failed to take portfolio snapshot: {e}")

    def _build_holding_contexts(
        self, holdings: list[typing.Any]
    ) -> list[SignalContext]:
        """Build signal evaluation contexts for held and targeted assets."""
        contexts = []
        for holding in holdings:
            if holding.asset_code in ("TAKAS", "YATIRIM"):
                continue
            try:
                current_price = self._market.get_fund_price(holding.asset_code)
                try:
                    history = self._market.get_fund_history(
                        holding.asset_code,
                        start_date=date.today().replace(
                            month=max(1, date.today().month - 3)
                        ),
                        end_date=date.today(),
                    )
                except Exception as e_hist:
                    logger.warning(
                        f"Failed to fetch history for {holding.asset_code}: {e_hist}"
                    )
                    history = []

                policy_rate = self._market.get_policy_rate()

                ctx = SignalContext(
                    asset_code=holding.asset_code,
                    current_price=current_price,
                    cost_basis=holding.cost_basis,
                    price_history=history,
                    policy_rate=policy_rate,
                    inflation_rate=0.32,
                    asset_type=holding.asset_type,
                )
                contexts.append(ctx)
            except Exception as e:
                logger.warning(f"Could not build context for {holding.asset_code}: {e}")

        held_codes = {h.asset_code for h in holdings}
        for target in self._config.portfolio.targets:
            if target.asset_code not in held_codes and target.asset_code != "IPO_FUND":
                try:
                    price = self._market.get_fund_price(target.asset_code)
                    if price and price > 0:
                        try:
                            history = self._market.get_fund_history(
                                target.asset_code,
                                start_date=date.today().replace(
                                    month=max(1, date.today().month - 3)
                                ),
                                end_date=date.today(),
                            )
                        except Exception:
                            history = []
                        ctx = SignalContext(
                            asset_code=target.asset_code,
                            current_price=price,
                            price_history=history,
                            policy_rate=self._market.get_policy_rate(),
                            inflation_rate=0.32,
                            asset_type=target.asset_type,
                        )
                        contexts.append(ctx)
                except Exception as e:
                    logger.warning(
                        f"Could not build context for target {target.asset_code}: {e}"
                    )
        return contexts

    def _evaluate_ipo_signals(self, holdings: list[typing.Any]) -> list[typing.Any]:
        """Evaluate active IPO signals for unheld IPO assets."""
        try:
            active_ipos = self._market.get_active_ipos()
            held_asset_codes = {h.asset_code for h in holdings}
            unheld_active_ipos = [
                ipo
                for ipo in active_ipos
                if ipo.get("asset_code") not in held_asset_codes
            ]
            current_regime = self._signal_engine.evaluate_market_regime()
            import typing

            return typing.cast(
                list[typing.Any],
                self._signal_engine.evaluate_ipos(
                    unheld_active_ipos, market_regime=current_regime
                ),
            )
        except Exception as e:
            logger.warning(f"IPO evaluation failed: {e}")
            return []

    def _detect_and_handle_regime_shift(self, holdings: list[typing.Any]) -> None:
        """Detect potential market regime shifts and update configuration if detected."""
        try:
            price_histories = {}
            for holding in holdings:
                try:
                    hist = self._market.get_fund_history(
                        holding.asset_code,
                        start_date=date.today().replace(
                            month=max(1, date.today().month - 3)
                        ),
                        end_date=date.today(),
                    )
                    if hist:
                        price_histories[holding.asset_code] = hist
                except Exception:
                    pass

            if "TIE" not in price_histories:
                try:
                    tie_hist = self._market.get_fund_history(
                        "TIE",
                        start_date=date.today().replace(
                            month=max(1, date.today().month - 3)
                        ),
                        end_date=date.today(),
                    )
                    if tie_hist:
                        price_histories["TIE"] = tie_hist
                except Exception:
                    pass

            market_data = {
                "price_histories": price_histories,
                "policy_rate": self._market.get_policy_rate(),
                "inflation": 0.32,
            }
            new_regime = self._regime_detector.detect_regime(market_data)
        except Exception as e:
            logger.warning(f"Advanced regime detection failed: {e}")
            new_regime = self._signal_engine.evaluate_market_regime()

        current_regime = self._config.portfolio.active_regime

        if new_regime != current_regime:
            logger.info(
                f"Regime shift detected: {current_regime.value} -> {new_regime.value}"
            )
            self._config.portfolio.active_regime = new_regime
            from src.core.config import save_config

            save_config(self._config, CONFIG_PATH)

            alert_key = f"regime_shift_{current_regime.value}_to_{new_regime.value}_{date.today().isoformat()}"
            if self._should_send_alert(alert_key):
                self._notification.send_system_alert(
                    "Market Regime Shift Detected",
                    f"The market regime has automatically shifted from {current_regime.value} to {new_regime.value} "
                    f"based on active technical and macro signals.\n\n"
                    f"Target allocations have been updated. The rebalancer will evaluate drift at the next scheduled check.",
                )

    def evaluate_signals(self) -> None:
        """Run signal evaluation on all holdings."""
        logger.info("Evaluating signals...")
        try:
            holdings = self._tracker.get_holdings()
            if not holdings:
                logger.info("No holdings to evaluate.")
                return

            contexts = self._build_holding_contexts(holdings)
            new_signals = self._signal_engine.evaluate(contexts) if contexts else []
            ipo_signals = self._evaluate_ipo_signals(holdings)
            all_new_signals = new_signals + ipo_signals

            if all_new_signals:
                logger.info(f"Generated {len(all_new_signals)} new signal(s)")
                for signal in all_new_signals:
                    alert_key = f"signal_{signal.asset_code}_{signal.signal_type.value}_{date.today().isoformat()}"
                    if not self._should_send_alert(alert_key):
                        continue
                    try:
                        self._notification.send_signal_alert(signal)
                        logger.info(
                            f"Alert sent for signal: {signal.signal_type.value} on {signal.asset_code}"
                        )
                    except Exception as e:
                        logger.error(f"Failed to send signal alert: {e}")
            else:
                logger.info("No new signals generated.")

            self._detect_and_handle_regime_shift(holdings)

        except Exception as e:
            logger.error(f"Signal evaluation failed: {e}")

    def check_kap_disclosures(self) -> None:
        """Fetch and evaluate recent KAP disclosures."""
        if not self._config.kap.enabled:
            return

        if not self._kap_adapter or not self._kap_analyzer:
            logger.warning(
                "KAP adapter or analyzer not initialized. Skipping KAP check."
            )
            return

        # Only run during market hours (09:30 - 18:30 TRT) on weekdays
        now = datetime.now(TRT)
        if now.weekday() >= 5:
            return
        current_minute = now.hour * 60 + now.minute
        start_minute = 9 * 60 + 30
        end_minute = 18 * 60 + 30
        if not (start_minute <= current_minute <= end_minute):
            return

        logger.info("Checking KAP disclosures...")
        try:
            watched_tickers = list(self._config.kap.watched_tickers)

            holdings = self._tracker.get_holdings()
            for h in holdings:
                if h.asset_code not in watched_tickers:
                    watched_tickers.append(h.asset_code)

            try:
                active_ipos = self._market.get_active_ipos()
                for ipo in active_ipos:
                    if ipo.get("status") in ("ACTIVE", "UPCOMING"):
                        code = ipo.get("asset_code")
                        if code and code not in watched_tickers:
                            watched_tickers.append(code)
            except Exception as e:
                logger.warning(f"Could not fetch active IPOs for KAP watchlist: {e}")

            raw_disc = self._kap_adapter.fetch_recent_disclosures()

            triggered_discs = self._signal_engine.evaluate_kap_disclosures(
                raw_disclosures=raw_disc,
                adapter=self._kap_adapter,
                analyzer=self._kap_analyzer,
                watched_tickers=watched_tickers,
            )

            if triggered_discs:
                logger.info(
                    f"KAP disclosures triggered {len(triggered_discs)} alert(s)!"
                )
                for disc in triggered_discs:
                    alert_key = f"kap_{disc.stock_code}_{disc.disclosure_index}"
                    if not self._should_send_alert(alert_key):
                        continue
                    try:
                        self._notification.send_kap_alert(disc)
                        logger.info(
                            f"KAP Alert email sent for {disc.stock_code} (index: {disc.disclosure_index})"
                        )
                    except Exception as e:
                        logger.error(f"Failed to send KAP alert email: {e}")
            else:
                logger.info("No new KAP alerts triggered.")

        except Exception as e:
            logger.error(f"KAP disclosures check failed: {e}")

    def check_data_staleness(self) -> None:
        """Check if market data has become stale (>60m) during active market hours."""
        now = datetime.now(TRT)
        if now.weekday() >= 5:
            return  # Weekend

        current_minute = now.hour * 60 + now.minute
        if not (9 * 60 <= current_minute <= 18 * 60):
            return  # Outside market hours

        try:
            # Check price snapshot timestamps
            snapshots = self._storage.get_latest_price_snapshots()
            if not snapshots:
                is_stale = True
                latest_ts_str = "None"
            else:
                latest_ts = max(s.timestamp for s in snapshots.values())
                # Handle tz awareness
                now_naive = datetime.now()
                latest_naive = (
                    latest_ts.replace(tzinfo=None)
                    if hasattr(latest_ts, "tzinfo") and latest_ts.tzinfo
                    else latest_ts
                )
                diff_minutes = (now_naive - latest_naive).total_seconds() / 60.0
                is_stale = diff_minutes > 60.0
                latest_ts_str = latest_ts.strftime("%Y-%m-%d %H:%M:%S")

            if is_stale:
                alert_key = f"stale_data_warning_{now.strftime('%Y%m%d_%H')}"
                if self._should_send_alert(alert_key):
                    self._notification.send_system_alert(
                        "Market Data Staleness Warning",
                        f"Market price snapshots have not updated in over 60 minutes during active trading hours.\n\n"
                        f"Latest Price Snapshot: {latest_ts_str}\n"
                        f"Current Time: {now.strftime('%Y-%m-%d %H:%M:%S TRT')}\n\n"
                        f"Please check background worker or market API status.",
                    )
                    logger.warning(
                        f"Market data staleness alert sent. Latest snapshot: {latest_ts_str}"
                    )
        except Exception as e:
            logger.error(f"Staleness watchdog check failed: {e}")

    def send_daily_report(self) -> None:
        """Send daily portfolio summary email."""
        logger.info("Sending daily report...")
        try:
            snapshot = self._valuator.get_portfolio_snapshot()
            signals = self._signal_engine.get_active_signals()
            self._notification.send_daily_report(snapshot, signals)
            logger.info("Daily report sent.")
        except Exception as e:
            logger.error(f"Failed to send daily report: {e}")

    def send_weekly_report(self) -> None:
        """Send weekly performance report."""
        logger.info("Sending weekly report...")
        try:
            snapshots = self._repository.get_portfolio_value_history(days=7)
            signals = self._storage.get_signals(active_only=False)
            self._notification.send_weekly_report(snapshots, signals)
            logger.info("Weekly report sent.")
        except Exception as e:
            logger.error(f"Failed to send weekly report: {e}")

    def check_rebalance(self) -> None:
        """Check if portfolio needs rebalancing and alert if so, enforcing RiskManager filters."""
        logger.info("Checking rebalance...")
        try:
            summary = self._valuator.get_portfolio_summary()
            if self._rebalancer.needs_rebalance(summary):
                rebalance_orders = self._rebalancer.generate_rebalance_orders(summary)
                if rebalance_orders:
                    from decimal import Decimal

                    from src.core.models import MarketRegime, Order

                    raw_orders = [
                        Order(
                            asset_code=o.asset_code,
                            action=o.action,
                            amount=o.amount,
                            reason=o.reason,
                        )
                        for o in rebalance_orders
                    ]
                    current_regime = getattr(
                        self._config.portfolio, "active_regime", MarketRegime.NEUTRAL
                    )
                    filtered_orders = self._risk_manager.filter_orders(
                        raw_orders, summary, current_regime=current_regime
                    )
                    valid_orders = [
                        o for o in filtered_orders if o.amount > Decimal("0")
                    ]
                    if valid_orders:
                        alert_key = f"rebalance_{date.today().isoformat()}"
                        if self._should_send_alert(alert_key):
                            order_text = "\n".join(
                                f"  {o.action.value} {o.amount:.2f} TL of {o.asset_code} "
                                f"({o.reason})"
                                for o in valid_orders
                            )
                            self._notification.send_system_alert(
                                "Rebalance Needed",
                                f"Your portfolio has drifted beyond threshold.\n\n"
                                f"Risk-evaluated suggested orders:\n{order_text}\n\n"
                                f"Execute these trades via İşCep.",
                            )
                            logger.info(
                                f"Rebalance alert sent with {len(valid_orders)} order(s)."
                            )
            else:
                logger.info("Portfolio within bounds, no rebalance needed.")
        except Exception as e:
            logger.error(f"Rebalance check failed: {e}")

    def run_shadow_cycle(self) -> None:
        """Run daily mark-to-market shadow valuation across STAGED strategy profiles."""
        logger.info("Executing shadow trading evaluation cycle...")
        try:
            shadow_service = self._shadow_service or (
                self._components.get("shadow_service") if self._components else None
            )
            if shadow_service:
                snapshots = shadow_service.run_shadow_cycle()
                logger.info(
                    f"Evaluated {len(snapshots)} shadow portfolio snapshot(s)."
                )
            else:
                logger.warning(
                    "Shadow service not configured. Skipping shadow cycle."
                )
        except Exception as e:
            logger.error(f"Shadow trading evaluation cycle failed: {e}")

    def evaluate_model_degradation(self) -> None:
        """Run SR 11-7 model degradation circuit breaker checks across ACTIVE strategy profiles."""
        logger.info("Evaluating model degradation circuit breakers...")
        try:
            strategy_repo = self._strategy_repo or (
                self._components.get("strategy_repository")
                if self._components
                else None
            )
            if not strategy_repo:
                logger.warning(
                    "Strategy repository not available. Skipping model degradation evaluation."
                )
                return

            from src.core.models import StrategyProfileStatus
            from src.services.strategies import ModelDegradationCircuitBreaker

            breaker = ModelDegradationCircuitBreaker(
                strategy_repository=strategy_repo,
                storage=self._storage,
            )

            snapshots = (
                self._storage.get_portfolio_snapshots()
                if (self._storage and hasattr(self._storage, "get_portfolio_snapshots"))
                else []
            )
            live_returns: list[float] = []
            if len(snapshots) >= 2:
                sorted_snaps = sorted(snapshots, key=lambda s: s.timestamp)
                for i in range(1, len(sorted_snaps)):
                    prev = float(sorted_snaps[i - 1].total_value)
                    curr = float(sorted_snaps[i].total_value)
                    if prev > 0:
                        live_returns.append((curr - prev) / prev)

            active_profiles = strategy_repo.list_profiles(
                status=StrategyProfileStatus.ACTIVE
            )
            for profile in active_profiles:
                eval_res = breaker.evaluate_profile_health(
                    profile=profile,
                    live_returns=live_returns,
                    backtest_returns=profile.baseline_daily_returns or [],
                )
                if eval_res.is_tripped:
                    logger.warning(
                        f"Model degradation circuit breaker tripped for {profile.id} ({profile.name}): {eval_res.tripped_reason}"
                    )
                    breaker.trip_and_demote_profile(
                        profile.id,
                        reason=eval_res.tripped_reason or "Degradation breach",
                    )
                    alert_key = f"degrade_{profile.id}_{date.today().isoformat()}"
                    if self._should_send_alert(alert_key) and self._notification:
                        self._notification.send_system_alert(
                            f"Model Degradation Alert: {profile.name}",
                            f"Strategy profile {profile.id} ({profile.taxonomy.value}) has been automatically demoted to ARCHIVED due to model degradation:\n\n"
                            f"Reason: {eval_res.tripped_reason}\n"
                            f"Tracking Error: {eval_res.tracking_error:.4f} (Threshold: {eval_res.tracking_error_threshold:.4f})\n"
                            f"Drawdown: {eval_res.drawdown:.2%} (Tolerance: {eval_res.max_drawdown_tolerance:.2%})\n\n"
                            f"Active tactical signals have been purged.",
                        )
        except Exception as e:
            logger.error(f"Model degradation evaluation failed: {e}")

    def run_all(self, include_reports: bool = False) -> None:
        """Run all tasks once (for Task Scheduler single-shot mode)."""
        logger.info("=== Running all scheduled tasks ===")
        self.fetch_and_cache_prices()
        self.take_portfolio_snapshot()
        self.evaluate_signals()
        self.check_kap_disclosures()
        self.check_rebalance()
        self.run_shadow_cycle()
        self.evaluate_model_degradation()
        if include_reports:
            self.send_daily_report()
            self.send_weekly_report()
        logger.info("=== All tasks complete ===")


def main() -> None:
    """Run the scheduler tasks once."""
    config = load_config(CONFIG_PATH)
    components = build_app(config)
    scheduler = MediciScheduler(components)

    logger.info("Running in one-shot mode.")
    include_reports = "--daily-report" in sys.argv or "--with-reports" in sys.argv
    scheduler.run_all(include_reports=include_reports)

    components["storage"].close()
    logger.info(
        "For continuous scheduling, please run the ARQ worker using: python -m arq src.worker.WorkerSettings"
    )


if __name__ == "__main__":
    main()
