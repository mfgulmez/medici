import logging
import copy
from datetime import datetime, timedelta, date
from typing import Dict, List, Any, Optional
from decimal import Decimal
from dateutil.relativedelta import relativedelta
import numpy as np

from src.backtest.models import (
    WalkForwardWindow,
    WalkForwardResult,
    DailySnapshot,
    WALK_FORWARD_PRESETS,
)

logger = logging.getLogger(__name__)


class WalkForwardAnalyzer:
    """
    Rolling window walk-forward analysis for Turkish Market.

    Process:
    1. Splits historical date range into rolling train/test windows (e.g. 4 months train, 1 month test).
    2. In each window, runs grid search optimization on the training set to find optimal parameters.
    3. Executes out-of-sample (OOS) backtest on the test set using those optimal parameters.
    4. Aggregates all out-of-sample daily snapshots and performance metrics.
    5. Calculates Walk-Forward Efficiency (WFE) = OOS Average Return / IS Average Return.
       WFE > 0.5 indicates a robust strategy resistant to overfitting.
    """

    def __init__(
        self,
        engine,
        optimizer=None,
        train_months: int = 4,
        test_months: int = 1,
        min_trades_per_window: int = 2,
        preset: Optional[str] = None,
    ):
        self.base_engine = engine
        from src.backtest.optimizer import StrategyOptimizer

        self.optimizer = optimizer or StrategyOptimizer(engine)
        self.preset = preset
        if preset and preset in WALK_FORWARD_PRESETS:
            cfg = WALK_FORWARD_PRESETS[preset]
            train_months = cfg["train_months"]
            test_months = cfg["test_months"]
        self.train_months = train_months
        self.test_months = test_months
        self.min_trades_per_window = min_trades_per_window

    def run(
        self,
        funds: List[str],
        param_grid: Optional[Dict[str, List[Any]]] = None,
        preset: Optional[str] = None,
        objective: str = "sharpe",
    ) -> WalkForwardResult:
        """Run rolling walk-forward analysis over the base engine's date range."""
        if param_grid is None:
            param_grid = {
                "rsi_oversold": [25, 30],
                "dip_buy_atr_multiplier": [1.5, 2.0],
            }
        active_preset = preset or self.preset
        if active_preset and active_preset in WALK_FORWARD_PRESETS:
            cfg = WALK_FORWARD_PRESETS[active_preset]
            self.train_months = cfg["train_months"]
            self.test_months = cfg["test_months"]
            preset_name = active_preset
        else:
            preset_name = f"custom_{self.train_months}_{self.test_months}"

        start_date = self.base_engine.config.start_date
        end_date = self.base_engine.config.end_date

        windows: List[WalkForwardWindow] = []
        combined_oos_snapshots: List[DailySnapshot] = []

        current_train_start = start_date
        window_id = 1

        # Check if total duration allows at least 1 standard window; if not, use proportional days fallback
        first_train_end = (
            start_date + relativedelta(months=self.train_months) - timedelta(days=1)
        )
        first_test_start = first_train_end + timedelta(days=1)

        use_days_fallback = False
        train_days_fb = 0
        test_days_fb = 0
        if first_test_start >= end_date and (end_date - start_date).days >= 15:
            total_days = (end_date - start_date).days
            train_days_fb = max(10, int(total_days * 0.7))
            test_days_fb = max(5, total_days - train_days_fb)
            use_days_fallback = True
            logger.info(
                f"Duration ({start_date} to {end_date}) shorter than {self.train_months}M+{self.test_months}M. Using proportional fallback: {train_days_fb}d Train / {test_days_fb}d Test."
            )

        # We track running capital and holdings across OOS test windows to simulate continuous compounding
        current_capital = self.base_engine.config.initial_capital
        current_holdings = copy.deepcopy(self.base_engine.config.initial_holdings)

        while True:
            # Calculate window boundaries
            if use_days_fallback:
                train_end = (
                    current_train_start
                    + timedelta(days=train_days_fb)
                    - timedelta(days=1)
                )
                test_start = train_end + timedelta(days=1)
                test_end = test_start + timedelta(days=test_days_fb) - timedelta(days=1)
            else:
                train_end = (
                    current_train_start
                    + relativedelta(months=self.train_months)
                    - timedelta(days=1)
                )
                test_start = train_end + timedelta(days=1)
                test_end = (
                    test_start
                    + relativedelta(months=self.test_months)
                    - timedelta(days=1)
                )

            if test_start >= end_date:
                break
            if test_end > end_date:
                test_end = end_date

            logger.info(
                f"Walk-Forward Window {window_id}: Train [{current_train_start} to {train_end}], Test [{test_start} to {test_end}]"
            )

            # 1. Optimize on training window
            # Create a temporary optimizer with an engine scoped to the training window
            train_engine = self.optimizer.create_engine_with_params(
                {},
                start_date=current_train_start,
                end_date=train_end,
                initial_capital=current_capital,
                initial_holdings=current_holdings,
            )
            train_optimizer = (
                self.optimizer.clone(train_engine)
                if hasattr(self.optimizer, "clone")
                else self.optimizer
            )
            opt_res = train_optimizer.optimize(
                funds, param_grid, method="grid", objective=objective
            )
            best_params = opt_res.best_params

            # Find train stats for the best params from all_results
            best_train_ret = 0.0
            best_train_sharpe = 0.0
            if opt_res.all_results:
                best_record = opt_res.all_results[0]
                best_train_ret = best_record.get("return_pct", 0.0)
                best_train_sharpe = best_record.get("sharpe", 0.0)

            # 2. Run out-of-sample (OOS) backtest on test window with best_params
            oos_engine = self.optimizer.create_engine_with_params(
                best_params,
                start_date=test_start,
                end_date=test_end,
                initial_capital=current_capital,
                initial_holdings=current_holdings,
            )
            oos_res = oos_engine.run(funds)

            # 3. Record window statistics
            w = WalkForwardWindow(
                window_id=window_id,
                train_start=current_train_start.isoformat(),
                train_end=train_end.isoformat(),
                test_start=test_start.isoformat(),
                test_end=test_end.isoformat(),
                best_params=best_params,
                train_return_pct=float(best_train_ret),
                train_sharpe=float(best_train_sharpe),
                test_return_pct=float(oos_res.total_return_pct),
                test_sharpe=float(oos_res.sharpe_ratio),
                test_max_dd_pct=float(oos_res.max_drawdown_pct),
                test_trades_count=int(oos_res.total_trades_executed),
            )
            windows.append(w)

            # 4. Chain OOS snapshots and state for next window
            combined_oos_snapshots.extend(oos_res.daily_snapshots)
            current_capital = oos_res.final_value
            if oos_res.daily_snapshots:
                last_snap = oos_res.daily_snapshots[-1]
                current_holdings = copy.deepcopy(last_snap.holdings)

            # Advance rolling window by test_months or test_days_fb
            if use_days_fallback:
                current_train_start = current_train_start + timedelta(days=test_days_fb)
            else:
                current_train_start = current_train_start + relativedelta(
                    months=self.test_months
                )
            window_id += 1

            if test_end == end_date:
                break

        # Calculate WFE
        if not windows:
            return WalkForwardResult(
                preset_name=preset_name,
                train_months=self.train_months,
                test_months=self.test_months,
                windows=[],
                total_oos_return_pct=0.0,
                avg_is_return_pct=0.0,
                avg_oos_return_pct=0.0,
                wfe=0.0,
                is_robust=False,
                combined_oos_snapshots=[],
            )

        total_oos_return = float(
            (
                (current_capital - self.base_engine.config.initial_capital)
                / self.base_engine.config.initial_capital
            )
            * 100
        )

        # Normalize IS return for fair comparison with test window
        norm_is_returns = []
        oos_returns = []
        for w in windows:
            oos_returns.append(w.test_return_pct)
            # Normalization factor: test_duration / train_duration
            if use_days_fallback:
                norm_is = w.train_return_pct * (test_days_fb / max(1, train_days_fb))
            else:
                norm_is = w.train_return_pct * (
                    self.test_months / max(1, self.train_months)
                )
            norm_is_returns.append(norm_is)

        avg_is = float(np.mean(norm_is_returns))
        avg_oos = float(np.mean(oos_returns))

        if avg_is > 0:
            wfe = float(avg_oos / avg_is)
        elif avg_oos > 0:
            wfe = 1.0
        else:
            wfe = 0.0

        is_robust = (wfe > 0.5) and (total_oos_return > 0.0)

        return WalkForwardResult(
            preset_name=preset_name,
            train_months=self.train_months,
            test_months=self.test_months,
            windows=windows,
            total_oos_return_pct=total_oos_return,
            avg_is_return_pct=avg_is,
            avg_oos_return_pct=avg_oos,
            wfe=wfe,
            is_robust=is_robust,
            combined_oos_snapshots=combined_oos_snapshots,
        )

    def run_multi_preset(
        self,
        funds: List[str],
        param_grid: Dict[str, List[Any]],
        presets: Optional[List[str]] = None,
        objective: str = "sharpe",
    ) -> Dict[str, WalkForwardResult]:
        """Run walk-forward analysis across multiple Turkish market presets and compare WFE."""
        if presets is None:
            presets = list(WALK_FORWARD_PRESETS.keys())

        results = {}
        for p in presets:
            logger.info(f"Running multi-preset walk-forward for preset: {p}")
            res = self.run(funds, param_grid, preset=p, objective=objective)
            results[p] = res
        return results
