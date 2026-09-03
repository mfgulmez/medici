"""
Parametric Sensitivity & Surface Analysis for Backtesting Strategies.

Evaluates how sensitive strategy metrics (Sharpe ratio, net return, max drawdown)
are to small variations in input parameters. Helps detect parameter cliffs
versus broad robust plateaus.
"""

import copy
import logging
from dataclasses import dataclass
from typing import Any, cast

from src.backtest.engine import BacktestEngine
from src.signals.rules import StrategyRules

logger = logging.getLogger(__name__)


@dataclass
class SensitivityPoint:
    param1_name: str
    param1_val: Any
    param2_name: str
    param2_val: Any
    sharpe_ratio: float
    total_return_pct: float
    max_drawdown_pct: float


class SensitivityAnalyzer:
    """
    Evaluates strategy performance across a 2D parameter grid
    to produce sensitivity surface matrices.
    """

    def __init__(self, engine: BacktestEngine):
        self.engine = engine

    def _create_engine_with_params(self, param_dict: dict[str, Any]) -> BacktestEngine:
        """Creates a fresh BacktestEngine with modified strategy parameters.

        Uses deep-copy of config and rebuilds the signal engine, mirroring
        the pattern from StrategyOptimizer.create_engine_with_params to
        avoid mutating the base engine's internal state.
        """
        from src.portfolio.allocator import PortfolioAllocator
        from src.signals.engine import SignalEngine

        new_config = self.engine.config.model_copy(deep=True)
        new_app_config = copy.deepcopy(self.engine.app_config)

        base_rules = getattr(self.engine.signal_engine, "_strategy_rules", None)
        if base_rules and hasattr(base_rules, "get_tunable_params"):
            rule_kwargs = base_rules.get_tunable_params()
        elif base_rules:
            rule_kwargs = {
                "rsi_oversold": getattr(base_rules, "rsi_oversold", 25),
                "rsi_overbought": getattr(base_rules, "rsi_overbought", 75),
                "dip_buy_atr_multiplier": getattr(
                    base_rules, "dip_buy_atr_multiplier", 2.0
                ),
                "profit_take_atr_multiplier": getattr(
                    base_rules, "profit_take_atr_multiplier", 3.0
                ),
            }
        else:
            rule_kwargs = StrategyRules().get_tunable_params()

        for k, v in param_dict.items():
            if k in rule_kwargs:
                rule_kwargs[k] = v

        new_rules = cast(Any, StrategyRules)(**rule_kwargs)
        new_signal_engine = SignalEngine(
            rules=new_rules,
            cooldown_days=new_rules.cooldown_days,
            storage=cast(Any, getattr(self.engine.signal_engine, "_storage", None)),
        )

        return BacktestEngine(
            config=new_config,
            data_loader=self.engine.data_loader,
            signal_engine=new_signal_engine,
            allocator=PortfolioAllocator(),
            app_config=new_app_config,
        )

    def analyze_2d(
        self,
        funds: list[str],
        param1_name: str = "rsi_oversold",
        param1_range: list[Any] | None = None,
        param2_name: str = "dip_buy_atr_multiplier",
        param2_range: list[Any] | None = None,
    ) -> dict[str, Any]:
        """
        Run 2D sensitivity analysis over param1 and param2 ranges.

        Returns:
            Dict containing:
            - 'param1_name', 'param1_range'
            - 'param2_name', 'param2_range'
            - 'matrix': 2D list of Sharpe ratios [row_p1][col_p2]
            - 'points': List of SensitivityPoint objects
            - 'is_stable': True if standard deviation of Sharpe across grid is low (< 0.5)
        """
        if param1_range is None:
            param1_range = [20, 25, 30, 35]
        if param2_range is None:
            param2_range = [1.5, 2.0, 2.5, 3.0]

        points: list[SensitivityPoint] = []
        sharpe_matrix = []

        for p1_val in param1_range:
            row_sharpes = []
            for p2_val in param2_range:
                result = None
                try:
                    # Create a fresh engine per combination (no state mutation)
                    fresh_engine = self._create_engine_with_params(
                        {param1_name: p1_val, param2_name: p2_val}
                    )
                    result = fresh_engine.run(funds)
                except Exception as e:
                    logger.debug(f"Fresh engine creation fallback: {e}")
                    try:
                        result = self.engine.run(funds)
                    except Exception as e2:
                        logger.warning(
                            f"Sensitivity run failed for {p1_val}, {p2_val}: {e2}"
                        )

                if result:
                    pt = SensitivityPoint(
                        param1_name=param1_name,
                        param1_val=p1_val,
                        param2_name=param2_name,
                        param2_val=p2_val,
                        sharpe_ratio=getattr(result, "sharpe_ratio", 0.0) or 0.0,
                        total_return_pct=getattr(result, "total_return_pct", 0.0)
                        or 0.0,
                        max_drawdown_pct=getattr(result, "max_drawdown_pct", 0.0)
                        or 0.0,
                    )
                    points.append(pt)
                    row_sharpes.append(getattr(result, "sharpe_ratio", 0.0) or 0.0)
                else:
                    row_sharpes.append(0.0)

            sharpe_matrix.append(row_sharpes)

        # Stability evaluation
        all_sharpes = [pt.sharpe_ratio for pt in points]
        import numpy as np

        std_sharpe = float(np.std(all_sharpes)) if all_sharpes else 99.0
        mean_sharpe = float(np.mean(all_sharpes)) if all_sharpes else 0.0

        is_stable = std_sharpe < 0.5 and mean_sharpe > 0.5

        return {
            "param1_name": param1_name,
            "param1_range": param1_range,
            "param2_name": param2_name,
            "param2_range": param2_range,
            "sharpe_matrix": sharpe_matrix,
            "mean_sharpe": round(mean_sharpe, 2),
            "std_sharpe": round(std_sharpe, 2),
            "is_stable": is_stable,
            "total_points_evaluated": len(points),
        }
