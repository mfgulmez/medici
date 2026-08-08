"""
Parametric Sensitivity & Surface Analysis for Backtesting Strategies.

Evaluates how sensitive strategy metrics (Sharpe ratio, net return, max drawdown)
are to small variations in input parameters. Helps detect parameter cliffs
versus broad robust plateaus.
"""

import logging
from dataclasses import dataclass
from typing import Optional, Any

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

    def analyze_2d(
        self,
        funds: list[str],
        param1_name: str = "rsi_oversold",
        param1_range: Optional[list[Any]] = None,
        param2_name: str = "dip_buy_atr_multiplier",
        param2_range: Optional[list[Any]] = None,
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

        base_rules = getattr(self.engine.signal_engine, "rules", {})

        for p1_val in param1_range:
            row_sharpes = []
            for p2_val in param2_range:
                # Update rules
                rules_kwargs = {
                    "rsi_oversold": base_rules.get("rsi_oversold", 25),
                    "rsi_overbought": base_rules.get("rsi_overbought", 75),
                    "dip_buy_atr_multiplier": base_rules.get(
                        "dip_buy_atr_multiplier", 2.0
                    ),
                    "profit_take_atr_multiplier": base_rules.get(
                        "profit_take_atr_multiplier", 3.0
                    ),
                }
                rules_kwargs[param1_name] = p1_val
                rules_kwargs[param2_name] = p2_val

                try:
                    updated_rules = StrategyRules(**rules_kwargs)
                    self.engine.signal_engine._rules = updated_rules.get_rules()

                    # Re-run simulation
                    result = self.engine.run(funds)

                    pt = SensitivityPoint(
                        param1_name=param1_name,
                        param1_val=p1_val,
                        param2_name=param2_name,
                        param2_val=p2_val,
                        sharpe_ratio=result.sharpe_ratio or 0.0,
                        total_return_pct=result.total_return_pct or 0.0,
                        max_drawdown_pct=result.max_drawdown_pct or 0.0,
                    )
                    points.append(pt)
                    row_sharpes.append(result.sharpe_ratio or 0.0)
                except Exception as e:
                    logger.warning(
                        f"Sensitivity run failed for {p1_val}, {p2_val}: {e}"
                    )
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
