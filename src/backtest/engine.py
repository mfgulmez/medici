import hashlib
import logging
import queue
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

import numpy as np
import numpy.typing as npt

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.metrics import PerformanceMetrics
from src.backtest.models import (
    BacktestConfig,
    BacktestResult,
    DailySnapshot,
)
from src.backtest.plotter import _compute_monthly_returns
from src.backtest.simulator import (
    MockMarketService,
    MockOEMS,
    MockStorage,
    _classify_asset,
)
from src.core.calendar import is_business_day
from src.core.config import AppConfig
from src.core.events import EventType, FillEvent, MarketEvent, OrderEvent, SignalEvent
from src.core.models import (
    AssetType,
    CircuitBreakerConfig,
    CircuitBreakerStatus,
    Holding,
    MarketRegime,
    TradeAction,
)
from src.core.taxonomy import TaxonomyRegistry
from src.portfolio.allocator import PortfolioAllocator
from src.portfolio.risk_manager import RiskManager
from src.portfolio.tracker import PortfolioTracker
from src.portfolio.valuator import PortfolioValuator
from src.signals.engine import SignalEngine
from src.signals.indicators import TechnicalIndicators
from src.signals.models import SignalContext
from src.signals.regime_detector import CompositeRegimeDetector

logger = logging.getLogger(__name__)


class BacktestEngine:
    """
    Orchestrates the entire backtest simulation.

    Improvements over the original dual-engine architecture:
    - Single unified engine (consolidated from src/backtest + src/backtester)
    - RiskManager integrated into order pipeline
    - Configurable risk-free rate from BacktestConfig (no more hardcoded values)
    - Valör settlement delay simulation via MockOEMS
    - Stopaj withholding tax simulation via MockOEMS
    - Market regime tracking (BULL/NEUTRAL/BEAR)
    - Extended metrics via PerformanceMetrics library
    - Multi-benchmark comparison (all 9 fund categories)
    """

    def __init__(
        self,
        config: BacktestConfig,
        data_loader: HistoricalDataLoader,
        signal_engine: SignalEngine,
        allocator: PortfolioAllocator,
        app_config: AppConfig,
    ):
        self.config = config
        self.data_loader = data_loader
        self.signal_engine = signal_engine
        self.allocator = allocator
        self.app_config = app_config

        # Override config flags for A/B testing
        if hasattr(self.allocator, "use_kelly"):
            setattr(self.allocator, "use_kelly", self.config.use_kelly)
        if hasattr(self.allocator, "use_atr"):
            setattr(self.allocator, "use_atr", self.config.use_atr)

        self.mock_storage = MockStorage()
        self.tracker = PortfolioTracker(self.mock_storage)
        setattr(self.mock_storage, "tracker", self.tracker)
        self.tracker.cash_balance = self.config.initial_capital

        self.market = MockMarketService(self.data_loader)
        self.market.set_date(self.config.start_date)

        # Initialize holdings at actual first-day prices
        for asset_code, qty in self.config.initial_holdings.items():
            real_price = self.market.get_latest_price(asset_code)
            if real_price <= Decimal("0"):
                real_price = Decimal("1.0")
            h = Holding(
                asset_code=asset_code,
                asset_type=AssetType.EQUITY,
                quantity=qty,
                cost_basis=real_price,
                purchase_date=datetime.now(UTC),
            )
            self.mock_storage.save_holding(h)

        self.oems = MockOEMS(self.tracker, self.market, self.config)
        self.valuator = PortfolioValuator(
            self.tracker, self.market, storage=self.mock_storage
        )

        # RiskManager integration
        self.risk_manager = None
        if self.config.enable_risk_manager:
            self.risk_manager = RiskManager(
                max_asset_weight=self.config.max_asset_weight
            )

        self.snapshots: list[DailySnapshot] = []
        self.error_log: list[str] = []

        # Market regime tracking (from backtester/simulator.py regime logic)
        self.current_regime = MarketRegime.NEUTRAL

        self.regime_detector = CompositeRegimeDetector()
        from typing import Any

        self.events: queue.Queue[Any] = queue.Queue()
        self._current_funds: list[str] = []
        self._last_accrual_date: date | None = None
        self.peak_prices: dict[str, Decimal] = {}
        self._total_cash_interest_earned: Decimal = Decimal("0")

        # Portfolio-level circuit breaker governance
        self.circuit_breaker_config: CircuitBreakerConfig = (
            getattr(self.config, "circuit_breaker_config", None)
            or CircuitBreakerConfig()
        )
        self.peak_portfolio_equity: Decimal = self.config.initial_capital
        self.circuit_breaker_status: CircuitBreakerStatus = CircuitBreakerStatus.NORMAL
        self.circuit_breaker_lockout_until: date | None = None

    def _check_portfolio_circuit_breaker(
        self, current_date: date, total_value: Decimal
    ) -> bool:
        """Checks trailing drawdown against max circuit breaker threshold and activates lockout."""
        if (
            not getattr(self, "circuit_breaker_config", None)
            or not self.circuit_breaker_config.enabled
        ):
            return False

        if total_value > self.peak_portfolio_equity:
            self.peak_portfolio_equity = total_value

        if self.peak_portfolio_equity <= Decimal("0"):
            return False

        dd = float(
            (self.peak_portfolio_equity - total_value) / self.peak_portfolio_equity
        )
        max_dd_thresh = (
            float(self.circuit_breaker_config.max_trailing_drawdown_pct) / 100.0
        )

        if dd >= max_dd_thresh:
            self.circuit_breaker_status = CircuitBreakerStatus.CIRCUIT_BREAKER_ACTIVE
            lockout_days = getattr(self.circuit_breaker_config, "lockout_days", 10)
            self.circuit_breaker_lockout_until = current_date + timedelta(
                days=lockout_days
            )
            logger.warning(
                f"[CIRCUIT_BREAKER] Trailing drawdown {dd * 100:.2f}% triggered on {current_date}. "
                f"Locking new BUY signals until {self.circuit_breaker_lockout_until}."
            )
            return True
        return False

    def _is_circuit_breaker_locked_out(self, current_date: date) -> bool:
        """Returns True if portfolio is currently in circuit breaker lockout period."""
        if (
            not getattr(self, "circuit_breaker_config", None)
            or not self.circuit_breaker_config.enabled
        ):
            return False
        if self.circuit_breaker_lockout_until is not None:
            if current_date <= self.circuit_breaker_lockout_until:
                return True
            else:
                self.circuit_breaker_status = CircuitBreakerStatus.NORMAL
                self.circuit_breaker_lockout_until = None
        return False

    def run(self, funds_to_trade: list[str]) -> BacktestResult:
        """Run the full backtest simulation."""

        logger.info(
            f"Starting Backtest from {self.config.start_date} to {self.config.end_date}"
        )
        logger.info(
            f"Config: rf={self.config.risk_free_rate}, "
            f"valor={self.config.simulate_valor}, "
            f"stopaj={self.config.simulate_stopaj}, "
            f"risk_mgr={self.config.enable_risk_manager}"
        )

        self.data_loader.simulation_end_date = self.config.end_date
        current_date = self.config.start_date
        self._current_funds = funds_to_trade

        while True:
            if self.events.empty():
                while current_date <= self.config.end_date and not is_business_day(
                    current_date
                ):
                    current_date += timedelta(days=1)
                if current_date > self.config.end_date:
                    break
                self.events.put(
                    MarketEvent(
                        date=datetime.combine(
                            current_date, datetime.min.time(), tzinfo=UTC
                        ),
                        asset_code="MARKET",
                        price=0.0,
                    )
                )
                current_date += timedelta(days=1)

            try:
                event = self.events.get(False)
            except queue.Empty:
                continue

            if event.type == EventType.MARKET:
                self._process_market_event(event)
            elif event.type == EventType.SIGNAL:
                self._process_signal_event(event)
            elif event.type == EventType.ORDER:
                self._process_order_event(event)
            elif event.type == EventType.FILL:
                self._process_fill_event(event)

        return self._generate_report()

    def _update_regime(self, current_date: date, funds_to_trade: list[str]) -> None:
        """
        Detect market regime using TIE as market proxy.
        Consolidated from src/backtester/simulator.py regime detection logic.
        """
        # Build market data
        from typing import Any

        current_policy_rate = Decimal(
            str(round(self.data_loader.get_policy_rate(current_date) * 100.0, 2))
        )
        market_data: dict[str, Any] = {
            "price_histories": {},
            "policy_rate": current_policy_rate,
            "usd_try_rate": [],
        }
        for fund in funds_to_trade:
            code = fund.split(":")[1] if ":" in fund else fund
            history = self.market.get_price_history(code, 60)
            if history:
                market_data["price_histories"][code] = history

        try:
            new_regime = self.regime_detector.detect_regime(market_data)
            # if we get NEUTRAL because of insufficient data, we might not want to override,
            # but detect_regime returns NEUTRAL gracefully.
            self.current_regime = new_regime
            return
        except Exception as e:
            logger.warning(f"Composite regime detector failed: {e}")

        # Fall back to old logic if detector fails
        # Find an equity fund to use as market proxy
        market_proxy = None
        for f in funds_to_trade:
            code = f.split(":")[1] if ":" in f else f
            if TaxonomyRegistry.classify(code) == AssetType.EQUITY:
                market_proxy = code
                break

        if not market_proxy:
            return  # Can't determine regime without equity proxy

        history = self.market.get_price_history(market_proxy, 60)
        if history is None or len(history) < 51:  # Need enough data for SMA(50)
            return

        prices_dec = [p.price for p in history]

        # Volatility check
        vol = TechnicalIndicators.annualized_volatility(prices_dec, period=20)

        # SMA crossover check
        crossover = TechnicalIndicators.sma_crossover(prices_dec, 20, 50)

        if vol is not None and vol > 0.35:
            self.current_regime = MarketRegime.BEAR
        elif crossover == "GOLDEN_CROSS":
            self.current_regime = MarketRegime.BULL
        elif crossover == "DEATH_CROSS":
            self.current_regime = MarketRegime.BEAR
        # Otherwise maintain current regime (no change on NONE)

    def _process_market_event(self, event: MarketEvent) -> None:
        current_date = (
            event.date.date() if isinstance(event.date, datetime) else event.date
        )
        self.data_loader.simulation_end_date = current_date
        self.market.set_date(current_date)
        try:
            self.oems.process_settlements(current_date)
            self.oems.process_pending_orders()

            # Process corporate actions (fund/stock share splits) on effective date (ADR 0008 / Ticket 01)
            from src.backtest.data_loader import KNOWN_FUND_SPLITS

            for h in list(self.tracker.get_holdings()):
                code = (
                    h.asset_code.split(":")[1] if ":" in h.asset_code else h.asset_code
                )
                if code in KNOWN_FUND_SPLITS:
                    for split_date, factor in KNOWN_FUND_SPLITS[code]:
                        if current_date == split_date:
                            self.tracker.apply_split(code, factor)
                            self.oems.purge_orders_for_asset(code)

            if getattr(
                self.config, "accrue_cash_yield", False
            ) and self.tracker.cash_balance > Decimal("0"):
                days_elapsed = (
                    (current_date - self._last_accrual_date).days
                    if hasattr(self, "_last_accrual_date") and self._last_accrual_date
                    else 1
                )
                if hasattr(self.data_loader, "get_policy_rate") and getattr(
                    self.data_loader, "policy_rate_history", None
                ):
                    dyn_rf = self.data_loader.get_policy_rate(
                        current_date, default_rate=self.config.risk_free_rate
                    )
                    rate_to_use = dyn_rf
                else:
                    rate_to_use = getattr(
                        self.config,
                        "cash_yield_annual_rate",
                        self.config.risk_free_rate,
                    )
                if rate_to_use > 1.0:
                    rate_to_use = rate_to_use / 100.0
                daily_factor = (Decimal("1.0") + Decimal(str(rate_to_use))) ** (
                    Decimal(str(days_elapsed)) / Decimal("365")
                ) - Decimal("1.0")
                interest_earned = self.tracker.cash_balance * daily_factor
                self.tracker.cash_balance += interest_earned
                self._total_cash_interest_earned += interest_earned
            elif getattr(
                self.config, "allow_margin", False
            ) and self.tracker.cash_balance < Decimal("0"):
                days_elapsed = (
                    (current_date - self._last_accrual_date).days
                    if hasattr(self, "_last_accrual_date") and self._last_accrual_date
                    else 1
                )
                margin_rate = getattr(self.config, "margin_interest_rate", 0.60)
                if margin_rate > 1.0:
                    margin_rate = margin_rate / 100.0
                daily_margin_rate = Decimal(str(margin_rate)) / Decimal("365")
                interest_charged = abs(self.tracker.cash_balance) * (
                    daily_margin_rate * Decimal(str(days_elapsed))
                )
                self.tracker.cash_balance -= interest_charged
            self._last_accrual_date = current_date

            # Evaluate Adaptive Stop-Loss Guardrails (ADR 0009 / Ticket 03)
            if self.risk_manager:
                for h in list(self.tracker.get_holdings()):
                    p = self.market.get_latest_price(h.asset_code)
                    if p > Decimal("0"):
                        prev_peak = self.peak_prices.get(h.asset_code, h.cost_basis)
                        current_peak = max(prev_peak, p)
                        self.peak_prices[h.asset_code] = current_peak

                        stop_res = self.risk_manager.evaluate_exit_guardrails(
                            h.asset_code, p, h.cost_basis, current_peak
                        )
                        if stop_res.should_exit and h.quantity > Decimal("0"):
                            logger.info(
                                f"[RiskManager] Triggered {stop_res.exit_type} exit on {h.asset_code} "
                                f"@ {p:.4f} (Drawdown: {stop_res.current_loss_pct:.2f}%)"
                            )
                            self.oems.execute_trade(
                                asset_code=h.asset_code,
                                asset_type=h.asset_type,
                                action=TradeAction.SELL,
                                quantity=h.quantity,
                            )
                            if h.asset_code in self.peak_prices:
                                del self.peak_prices[h.asset_code]

            self._update_regime(current_date, self._current_funds)

            lookback_needed = 350
            sr = getattr(self.signal_engine, "_strategy_rules", None)
            if sr is not None:
                sma_long_val = getattr(sr, "sma_long", None)
                if isinstance(sma_long_val, (int, float)):
                    lookback_needed = max(lookback_needed, int(sma_long_val) * 2)

            contexts = []
            for fund in self._current_funds:
                parts = fund.split(":")
                asset_code = parts[1] if len(parts) == 2 else fund
                asset_type = _classify_asset(asset_code)
                price = self.market.get_latest_price(asset_code)
                if price and price > 0:
                    history = self.market.get_price_history(asset_code, lookback_needed)
                    cb = Decimal("0.0")
                    for h in self.tracker.get_holdings():
                        if h.asset_code == asset_code:
                            cb = h.cost_basis
                            break
                    ctx = SignalContext(
                        asset_code=asset_code,
                        asset_type=asset_type,
                        current_price=price,
                        cost_basis=cb,
                        price_history=history,
                    )
                    contexts.append(ctx)

            new_signals = self.signal_engine.evaluate(contexts, as_of_date=current_date)
            if new_signals:
                summary = self.valuator.get_portfolio_summary()
                try:
                    ctx_map = {c.asset_code: c for c in contexts}
                    orders = self.allocator.allocate(new_signals, summary, ctx_map)

                    if self.risk_manager and orders:
                        orders = self.risk_manager.filter_orders(
                            orders, summary, current_regime=self.current_regime
                        )

                    for order in orders:
                        effective_amount = order.amount
                        if effective_amount <= Decimal("0"):
                            continue
                        p = self.market.get_latest_price(order.asset_code)
                        if p > Decimal("0"):
                            a_type = _classify_asset(
                                order.asset_code,
                                ctx_map[order.asset_code].asset_type
                                if order.asset_code in ctx_map
                                else None,
                            )
                            # Rebalance deadband: skip small orders under min threshold
                            min_trade_val = max(
                                Decimal("100.0"), summary.total_value * Decimal("0.001")
                            )
                            if (
                                effective_amount < min_trade_val
                                and order.action == TradeAction.BUY
                            ):
                                continue

                            # Lot Discretization & Atomic Divisibility Rule
                            if a_type == AssetType.EQUITY:
                                qty_dec = Decimal(int(effective_amount / p))
                                if qty_dec < Decimal("1.0"):
                                    curr_h = next(
                                        (
                                            h
                                            for h in self.tracker.get_holdings()
                                            if h.asset_code == order.asset_code
                                        ),
                                        None,
                                    )
                                    if (
                                        order.action == TradeAction.SELL
                                        and curr_h
                                        and curr_h.quantity == Decimal("1.0")
                                    ):
                                        qty_dec = Decimal("1.0")
                                    else:
                                        continue
                                qty = float(qty_dec)
                            elif a_type in (AssetType.TEFAS_FUND, AssetType.BES_FUND):
                                qty = float(
                                    (effective_amount / p).quantize(Decimal("0.000001"))
                                )
                            else:
                                qty = float(
                                    (effective_amount / p).quantize(Decimal("0.0001"))
                                )

                            o_type = getattr(order, "order_type", "MARKET")
                            o_type_str = (
                                o_type.value
                                if hasattr(o_type, "value")
                                else str(o_type)
                            )
                            self.events.put(
                                OrderEvent(
                                    asset_code=order.asset_code,
                                    asset_type=a_type.value
                                    if hasattr(a_type, "value")
                                    else str(a_type),
                                    action=order.action.value
                                    if hasattr(order.action, "value")
                                    else str(order.action),
                                    quantity=qty,
                                    order_type=o_type_str,
                                    limit_price=float(order.limit_price)
                                    if order.limit_price
                                    else None,
                                    stop_price=float(order.stop_price)
                                    if order.stop_price
                                    else None,
                                )
                            )
                except Exception as e:
                    logger.warning(f"Allocation failed on {current_date}: {e}")

        except Exception as e:
            msg = f"Error processing market event {current_date}: {e}"
            logger.error(msg)
            self.error_log.append(msg)

        # Drain and process all OrderEvents generated today BEFORE taking EOD snapshot
        while not self.events.empty():
            try:
                evt = self.events.get(False)
                if evt.type == EventType.ORDER:
                    self._process_order_event(evt)
                elif evt.type == EventType.SIGNAL:
                    self._process_signal_event(evt)
                elif evt.type == EventType.FILL:
                    self._process_fill_event(evt)
            except queue.Empty:
                break

        self._take_snapshot(current_date)

    def _process_signal_event(self, event: SignalEvent) -> None:
        pass

    def _process_order_event(self, event: OrderEvent) -> None:
        o_type = getattr(event, "order_type", "MARKET")
        o_type_str = o_type.value if hasattr(o_type, "value") else str(o_type)
        self.oems.execute_trade(
            asset_code=event.asset_code,
            asset_type=AssetType(event.asset_type)
            if hasattr(AssetType, "__call__")
            else getattr(AssetType, str(event.asset_type), AssetType.EQUITY),
            action=TradeAction(event.action)
            if hasattr(TradeAction, "__call__")
            else getattr(TradeAction, str(event.action), TradeAction.BUY),
            quantity=Decimal(str(event.quantity)),
            order_type=o_type_str,
            limit_price=Decimal(str(event.limit_price)) if event.limit_price else None,
            stop_price=Decimal(str(event.stop_price)) if event.stop_price else None,
        )

    def _process_fill_event(self, event: FillEvent) -> None:
        pass

    def _take_snapshot(self, current_date: date) -> None:
        """Record end-of-day portfolio state."""
        self.valuator.invalidate_cache()
        summary = self.valuator.get_portfolio_summary()
        holdings_dict = {h.asset_code: h.quantity for h in self.tracker.get_holdings()}

        # Calculate pending cash from unsettled valör trades
        pending_cash = (
            sum(ps["amount"] for ps in self.oems.pending_settlements)
            if self.oems.pending_settlements
            else Decimal("0")
        )

        snap = DailySnapshot(
            date=current_date.strftime("%Y-%m-%d"),
            total_value=summary.total_value + pending_cash,
            cash=self.tracker.cash_balance,
            pending_cash=pending_cash,
            holdings=holdings_dict,
            active_signals=len(self.signal_engine.get_active_signals()),
            regime=self.current_regime.value
            if hasattr(self.current_regime, "value")
            else str(self.current_regime),
        )
        self.snapshots.append(snap)

    def _generate_report(self) -> BacktestResult:
        """Generate comprehensive backtest report with all metrics."""
        final_value = (
            self.snapshots[-1].total_value
            if self.snapshots
            else self.config.initial_capital
        )
        total_return_pct = (
            float(
                (final_value - self.config.initial_capital)
                / self.config.initial_capital
            )
            * 100.0
        )

        # Calculate years elapsed
        total_days = (self.config.end_date - self.config.start_date).days
        years = max(total_days / 365.25, 0.01)

        # Calculate nominal CAGR
        cagr = (float(final_value) / float(self.config.initial_capital)) ** (
            1 / years
        ) - 1.0

        # Calculate Real Returns (Inflation Adjusted)
        cpi_start = (
            self.data_loader.get_cpi_index(self.config.start_date)
            if (
                getattr(self.config, "use_dynamic_inflation", True)
                and hasattr(self.data_loader, "get_cpi_index")
            )
            else None
        )
        cpi_end = (
            self.data_loader.get_cpi_index(self.config.end_date)
            if (
                getattr(self.config, "use_dynamic_inflation", True)
                and hasattr(self.data_loader, "get_cpi_index")
            )
            else None
        )

        if (
            isinstance(cpi_start, (int, float))
            and isinstance(cpi_end, (int, float))
            and cpi_start > 0
            and cpi_end > 0
        ):
            real_final_value = float(final_value) * (float(cpi_start) / float(cpi_end))
        else:
            inflation = float(self.config.inflation_annual_rate)
            real_final_value = float(final_value) / ((1.0 + inflation) ** years)

        real_total_return_pct = (
            (real_final_value - float(self.config.initial_capital))
            / float(self.config.initial_capital)
        ) * 100.0
        real_cagr = (real_final_value / float(self.config.initial_capital)) ** (
            1 / years
        ) - 1.0

        # Calculate daily returns
        daily_returns = []
        if len(self.snapshots) > 1:
            for i in range(1, len(self.snapshots)):
                prev = float(self.snapshots[i - 1].total_value)
                curr = float(self.snapshots[i].total_value)
                if prev > 0:
                    daily_returns.append((curr - prev) / prev)

        # --- Core metrics using risk_free_rate from config (single source of truth / dynamic series) ---
        snapshot_dates = [
            datetime.strptime(s.date, "%Y-%m-%d").date() for s in self.snapshots[1:]
        ]
        if (
            hasattr(self.data_loader, "get_aligned_policy_rates")
            and getattr(self.data_loader, "policy_rate_history", None)
            and len(snapshot_dates) > 0
        ):
            rf_annual = self.data_loader.get_aligned_policy_rates(
                snapshot_dates, default_rate=self.config.risk_free_rate
            )
            rf_daily = float(np.mean(rf_annual)) / 252.0
        else:
            rf_annual = self.config.risk_free_rate
            rf_daily = float(rf_annual) / 252.0

        # Max Drawdown
        equity_curve = (
            np.array([float(s.total_value) for s in self.snapshots])
            if self.snapshots
            else np.array([])
        )
        max_dd = 0.0
        max_dd_duration = None
        max_dd_recovery = None

        if len(equity_curve) > 0:
            try:
                dd_result = PerformanceMetrics.max_drawdown(equity_curve)
                max_dd = dd_result["max_drawdown"]
                max_dd_duration = dd_result.get("duration_days")
                max_dd_recovery = dd_result.get("recovery_days")
            except Exception:
                # Fallback to simple calculation
                peak = equity_curve[0]
                for val in equity_curve:
                    if val > peak:
                        peak = val
                    dd = (peak - val) / peak if peak > 0 else 0
                    if dd > max_dd:
                        max_dd = dd

        # Sharpe Ratio (using config risk-free rate)
        sharpe = 0.0
        sortino = None
        calmar = None
        var_95 = None
        cvar_95 = None
        omega = None
        alpha_val = None
        beta_val = None
        r_sq = None
        info_ratio = None
        track_err = None
        pf = None
        wr = None
        exp = None
        max_cons_w = None
        max_cons_l = None
        benchmark_metrics = {}
        benchmark_curves = {}

        dr_array = np.array(daily_returns) if daily_returns else np.array([])

        if len(dr_array) > 2:
            try:
                # Risk-adjusted returns
                sharpe = PerformanceMetrics.sharpe_ratio(dr_array, rf_annual)
                sortino = PerformanceMetrics.sortino_ratio(dr_array, rf_annual)

                # Calmar
                if max_dd > 0:
                    years = len(dr_array) / 252.0
                    calmar = PerformanceMetrics.calmar_ratio(
                        total_return_pct / 100.0, max_dd, years
                    )

                # Risk metrics
                var_95 = PerformanceMetrics.value_at_risk(dr_array, confidence=0.95)
                cvar_95 = PerformanceMetrics.conditional_var(dr_array, confidence=0.95)
                omega = PerformanceMetrics.omega_ratio(dr_array, threshold=rf_daily)

                # Trade metrics
                trade_pnls = self._compute_trade_pnls()
                if trade_pnls:
                    pf = PerformanceMetrics.profit_factor(trade_pnls)
                    wr_result = PerformanceMetrics.win_rate(trade_pnls)
                    wr = wr_result["win_rate"]
                    exp = PerformanceMetrics.expectancy(trade_pnls)
                    cons = PerformanceMetrics.max_consecutive(trade_pnls)
                    max_cons_w = cons["max_consecutive_wins"]
                    max_cons_l = cons["max_consecutive_losses"]

                # Benchmark comparisons (for each benchmark fund that has data)
                for bm_code in self.config.benchmark_tickers:
                    bm_returns = self._get_benchmark_returns(bm_code)
                    if bm_returns is not None:
                        start_val = (
                            float(self.config.initial_capital)
                            if float(self.config.initial_capital) > 0
                            else 10000.0
                        )
                        bm_curve = [start_val]
                        for r in bm_returns:
                            bm_curve.append(bm_curve[-1] * (1.0 + float(r)))
                        benchmark_curves[bm_code] = bm_curve

                    if bm_returns is not None and len(bm_returns) == len(dr_array):
                        try:
                            ab = PerformanceMetrics.alpha_beta(
                                dr_array, bm_returns, rf_annual
                            )
                            ir = PerformanceMetrics.information_ratio(
                                dr_array, bm_returns
                            )
                            te = PerformanceMetrics.tracking_error(dr_array, bm_returns)
                            bm_total_return = float(np.prod(1 + bm_returns) - 1) * 100

                            benchmark_metrics[bm_code] = {
                                "alpha": ab["alpha"],
                                "beta": ab["beta"],
                                "r_squared": ab["r_squared"],
                                "information_ratio": ir,
                                "tracking_error": te,
                                "benchmark_return_pct": bm_total_return,
                            }

                            # Use primary equity benchmark for top-level alpha/beta
                            if bm_code == "TIE" or (
                                alpha_val is None and bm_code in ("TTE", "AYA")
                            ):
                                alpha_val = ab["alpha"]
                                beta_val = ab["beta"]
                                r_sq = ab["r_squared"]
                                info_ratio = ir
                                track_err = te
                        except Exception as e:
                            logger.debug(f"Benchmark metrics failed for {bm_code}: {e}")

            except ImportError:
                # Fallback if metrics module not available
                excess_returns = dr_array - rf_daily
                mean_excess = np.mean(excess_returns)
                std_excess = np.std(excess_returns, ddof=1)
                if std_excess > 1e-6:
                    sharpe = (mean_excess / std_excess) * np.sqrt(252)

        # Rolling metrics & analytics (Faz 2)
        rolling_sharpe_list = []
        rolling_dd_list = []
        rolling_beta_list = []
        return_dist = {}
        trade_sum = {}
        monthly_rets = {}

        if len(dr_array) > 2:
            try:
                window_sz = getattr(self.config, "rolling_window", 63)
                rolling_sharpe_list = PerformanceMetrics.rolling_sharpe(
                    dr_array, rf_annual, window=window_sz
                ).tolist()
                rolling_dd_list = PerformanceMetrics.rolling_drawdown(
                    equity_curve
                ).tolist()

                primary_bm = (
                    "TIE"
                    if "TIE" in benchmark_curves
                    else (
                        self.config.benchmark_tickers[0]
                        if self.config.benchmark_tickers
                        else None
                    )
                )
                if primary_bm and primary_bm in benchmark_curves:
                    bm_rets = self._get_benchmark_returns(primary_bm)
                    if bm_rets is not None and len(bm_rets) == len(dr_array):
                        rolling_beta_list = PerformanceMetrics.rolling_beta(
                            dr_array, bm_rets, window=window_sz
                        ).tolist()

                return_dist = PerformanceMetrics.return_distribution(dr_array)

                monthly_rets = _compute_monthly_returns(self.snapshots)

                trade_records = getattr(self.oems, "trade_records", [])
                trade_sum = PerformanceMetrics.trade_analytics(trade_records)
            except Exception as e_m:
                logger.warning(f"Extended rolling metrics calculation failed: {e_m}")

        # Compute SHA-256 hash of historical price data matrix for auditability
        try:
            ds_str = str(sorted(self.data_loader.price_history.items()))
            dataset_hash = hashlib.sha256(ds_str.encode("utf-8")).hexdigest()[:16]
        except Exception:
            dataset_hash = None

        # Performance Attribution (Ticket 04 / ADR 0010)
        total_cash_interest = float(
            getattr(self, "_total_cash_interest_earned", Decimal("0"))
        )
        trade_records = getattr(self.oems, "trade_records", [])
        attr = PerformanceMetrics.performance_attribution(
            initial_capital=float(self.config.initial_capital),
            final_value=float(final_value),
            trades=trade_records,
            daily_snapshots=self.snapshots,
            total_cash_interest=total_cash_interest,
        )

        return BacktestResult(
            config=self.config,
            final_value=final_value,
            total_return_pct=total_return_pct,
            cagr=cagr,
            real_total_return_pct=real_total_return_pct,
            real_cagr=real_cagr,
            max_drawdown_pct=max_dd * 100.0,
            sharpe_ratio=float(sharpe),
            daily_snapshots=self.snapshots,
            total_trades_executed=len(self.oems.executed_trades),
            error_log=self.error_log,
            dataset_hash=dataset_hash,
            engine_version="1.0.0",
            # Extended metrics
            sortino_ratio=sortino,
            calmar_ratio=calmar,
            alpha=alpha_val,
            beta=beta_val,
            r_squared=r_sq,
            information_ratio=info_ratio,
            tracking_error=track_err,
            var_95=var_95,
            cvar_95=cvar_95,
            omega_ratio=omega,
            profit_factor=pf,
            win_rate=wr,
            expectancy=exp,
            max_consecutive_wins=max_cons_w,
            max_consecutive_losses=max_cons_l,
            max_drawdown_duration_days=max_dd_duration,
            max_drawdown_recovery_days=max_dd_recovery,
            benchmark_metrics=benchmark_metrics,
            benchmark_curves=benchmark_curves,
            trade_log=getattr(self.oems, "trade_records", []),
            # Performance Attribution Decomposition (Ticket 04 / ADR 0010)
            pure_trading_return_pct=attr["pure_trading_return_pct"],
            cash_yield_return_pct=attr["cash_yield_return_pct"],
            pure_trading_sharpe=float(sharpe)
            if not self.config.accrue_cash_yield
            else None,
            total_stopaj_paid=Decimal(str(round(attr["total_stopaj_paid"], 2))),
            total_commissions_paid=Decimal(
                str(round(attr["total_commissions_paid"], 2))
            ),
            tax_drag_pct=attr["tax_drag_pct"],
            # Faz 2 analytics
            rolling_sharpe=rolling_sharpe_list,
            rolling_drawdown=rolling_dd_list,
            rolling_beta=rolling_beta_list,
            monthly_returns=monthly_rets,
            return_distribution=return_dist,
            trade_summary=trade_sum,
        )

    def _compute_trade_pnls(self) -> list[float]:
        """Extract net monetary P&L (in TRY) from executed trade records."""
        trade_records = getattr(self.oems, "trade_records", [])
        pnls = [
            float(t.pnl)
            for t in trade_records
            if hasattr(t, "pnl")
            and t.pnl is not None
            and getattr(t, "action", "") == "SELL"
        ]
        if pnls:
            return pnls

        # Fallback to FIFO lot tracking if trade_records lack PnL
        from collections import deque
        from typing import Any

        tax_lots: dict[str, deque[dict[str, Any]]] = {}
        for asset_code, qty in self.config.initial_holdings.items():
            price = self.market.get_latest_price(asset_code)
            if price <= Decimal("0"):
                price = Decimal("1.0")
            tax_lots[asset_code] = deque([{"qty": qty, "price": price}])

        pnls = []
        for trade in getattr(self.oems, "executed_trades", []):
            code = trade.asset_code
            if trade.action == TradeAction.BUY:
                if code not in tax_lots:
                    tax_lots[code] = deque()
                tax_lots[code].append({"qty": trade.quantity, "price": trade.price})
            elif trade.action == TradeAction.SELL:
                if code not in tax_lots or not tax_lots[code]:
                    continue

                sell_qty = trade.quantity
                total_cost = Decimal("0")
                total_sold = Decimal("0")

                while sell_qty > Decimal("0") and tax_lots[code]:
                    lot = tax_lots[code][0]
                    if lot["qty"] <= sell_qty:
                        total_cost += lot["qty"] * lot["price"]
                        total_sold += lot["qty"]
                        sell_qty -= lot["qty"]
                        tax_lots[code].popleft()
                    else:
                        total_cost += sell_qty * lot["price"]
                        total_sold += sell_qty
                        lot["qty"] -= sell_qty
                        sell_qty = Decimal("0")

                if total_sold > Decimal("0"):
                    monetary_pnl = float((trade.price * total_sold) - total_cost)
                    pnls.append(monetary_pnl)

        return pnls

    def _get_benchmark_returns(self, benchmark_code: str) -> npt.NDArray[Any] | None:
        """Get daily returns for a benchmark fund from historical data."""
        if len(self.snapshots) < 2:
            return None

        returns = []
        prev_price = None

        for snap in self.snapshots:
            d = date.fromisoformat(snap.date)
            price = self.data_loader.get_price(benchmark_code, d)
            if price is None and prev_price is not None:
                price = prev_price  # Forward fill

            if price is not None and prev_price is not None and float(prev_price) > 0:
                ret = (float(price) - float(prev_price)) / float(prev_price)
                returns.append(ret)
            elif prev_price is None and price is not None:
                pass  # First data point, no return yet
            else:
                returns.append(0.0)

            if price is not None:
                prev_price = price

        if not returns:
            return None

        return np.array(returns)
