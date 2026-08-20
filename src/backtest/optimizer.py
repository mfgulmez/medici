import copy
import logging
import time
from decimal import Decimal
from itertools import product
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from src.backtest.engine import BacktestEngine

import numpy as np

from src.backtest.models import (
    BacktestResult,
    OptimizationResult,
    StabilityReport,
)

logger = logging.getLogger(__name__)


class StrategyOptimizer:
    """
    Advanced strategy parameter optimization engine.

    Features:
    - Grid search optimization over strategy & portfolio parameters
    - Multiple objective functions (sharpe, sortino, calmar, return)
    - Parameter stability analysis (sensitivity to parameter perturbation)
    - Integration with Walk-Forward Analysis
    """

    def __init__(
        self, engine: Any = None, base_engine: Any = None, config: Any = None
    ) -> None:
        """
        Initialize with a base BacktestEngine instance.
        The data_loader from this engine will be shared across all simulation runs.
        """
        self.base_engine = engine or base_engine
        if not self.base_engine:
            raise ValueError(
                "An engine instance must be provided to StrategyOptimizer."
            )
        self.config = config or getattr(self.base_engine, "app_config", None)

    def clone(self, new_engine: Any) -> "StrategyOptimizer":
        """Clone optimizer with a new base engine."""
        return self.__class__(new_engine)

    def create_engine_with_params(
        self,
        param_dict: dict[str, Any],
        start_date: Any = None,
        end_date: Any = None,
        initial_capital: Any = None,
        initial_holdings: Any = None,
    ) -> "BacktestEngine":
        """Creates a fresh BacktestEngine instance with modified parameters and optional overrides."""
        new_config = self.base_engine.config.model_copy(deep=True)
        if start_date:
            new_config.start_date = start_date
        if end_date:
            new_config.end_date = end_date
        if initial_capital is not None:
            new_config.initial_capital = Decimal(str(initial_capital))
        if initial_holdings is not None:
            new_config.initial_holdings = copy.deepcopy(initial_holdings)

        for k, v in param_dict.items():
            if hasattr(new_config, k):
                setattr(new_config, k, v)

        new_app_config = copy.deepcopy(self.base_engine.app_config)
        for k, v in param_dict.items():
            if hasattr(new_app_config.portfolio, k):
                setattr(new_app_config.portfolio, k, v)
            if hasattr(new_app_config.signals, k):
                setattr(new_app_config.signals, k, v)

        # Rebuild rules and signal engine with updated indicator/rule parameters
        # Use get_tunable_params() from _strategy_rules if available, otherwise StrategyRules defaults
        base_rules = getattr(self.base_engine.signal_engine, "_strategy_rules", None)
        if base_rules and hasattr(base_rules, "get_tunable_params"):
            rule_kwargs = base_rules.get_tunable_params()
        elif base_rules:
            rule_kwargs = {
                "dip_buy_atr_multiplier": getattr(base_rules, "dip_buy_atr_multiplier", 2.0),
                "profit_take_atr_multiplier": getattr(base_rules, "profit_take_atr_multiplier", 3.0),
                "profit_take_ratio": getattr(base_rules, "profit_take_ratio", 0.25),
                "rsi_oversold": getattr(base_rules, "rsi_oversold", 25),
                "rsi_overbought": getattr(base_rules, "rsi_overbought", 75),
                "sma_short": getattr(base_rules, "sma_short", 20),
                "sma_long": getattr(base_rules, "sma_long", 50),
                "rsi_period": getattr(base_rules, "rsi_period", 14),
                "atr_period": getattr(base_rules, "atr_period", 14),
            }
        else:
            from src.signals.rules import StrategyRules
            rule_kwargs = StrategyRules().get_tunable_params()

        for k, v in param_dict.items():
            if k in rule_kwargs:
                rule_kwargs[k] = v

        from src.signals.engine import SignalEngine
        from src.signals.rules import StrategyRules

        new_rules = cast(Any, StrategyRules)(**rule_kwargs)
        new_signal_engine = SignalEngine(
            rules=new_rules,
            cooldown_days=new_rules.cooldown_days,
            storage=cast(
                Any, getattr(self.base_engine.signal_engine, "_storage", None)
            ),
        )

        from src.portfolio.allocator import PortfolioAllocator

        new_allocator = PortfolioAllocator()

        from src.backtest.engine import BacktestEngine

        return BacktestEngine(
            config=new_config,
            data_loader=self.base_engine.data_loader,
            signal_engine=new_signal_engine,
            allocator=new_allocator,
            app_config=new_app_config,
        )

    def _get_objective_score(self, res: BacktestResult, objective: str) -> float:
        if objective == "sharpe":
            return res.sharpe_ratio
        elif objective == "sortino":
            return res.sortino_ratio if res.sortino_ratio is not None else -999.0
        elif objective == "calmar":
            return res.calmar_ratio if res.calmar_ratio is not None else -999.0
        elif objective == "return":
            return float(res.total_return_pct)
        else:
            return res.sharpe_ratio

    def optimize(
        self,
        funds: list[str],
        param_grid: dict[str, list[Any]],
        method: str = "grid",
        objective: str = "sharpe",
        **kwargs: Any,
    ) -> OptimizationResult:
        """
        Run strategy parameter optimization.

        Args:
            funds: List of fund symbols to trade.
            param_grid: Dictionary mapping parameter names to list of candidate values.
            method: 'grid' for standard grid search, 'walk_forward' for out-of-sample walk-forward.
            objective: Metric to maximize ('sharpe', 'sortino', 'calmar', 'return').
        """
        start_time = time.time()

        if method == "walk_forward":
            from src.backtest.walk_forward import WalkForwardAnalyzer

            wf_analyzer = WalkForwardAnalyzer(self.base_engine, self)
            wf_res = wf_analyzer.run(funds, param_grid, objective=objective)
            exec_time = time.time() - start_time

            # Most recent training window's best parameters serve as deployed parameters
            best_params = wf_res.windows[-1].best_params if wf_res.windows else {}

            return OptimizationResult(
                best_params=best_params,
                best_score=float(wf_res.total_oos_return_pct),
                objective=objective,
                method=method,
                total_combinations_tested=sum(
                    len(w.best_params) for w in wf_res.windows
                )
                or 1,
                execution_time_seconds=exec_time,
                all_results=[],
                walk_forward_result=wf_res,
            )

        if method == "bayesian":
            return self._run_bayesian_optimization(
                funds, param_grid, objective, kwargs.get("max_evals", 30)
            )

        # Standard grid search or random search
        filtered_param_grid = {k: v for k, v in param_grid.items() if v}
        keys = list(filtered_param_grid.keys())
        value_lists = list(filtered_param_grid.values())
        combinations = list(product(*value_lists)) if keys else [()]

        # Random search sampling if requested or if combinations exceed limit
        max_evals = kwargs.get(
            "max_evals", 30 if method in ("random", "random_search") else 0
        )
        if (
            (method in ("random", "random_search") or max_evals > 0)
            and max_evals > 0
            and len(combinations) > max_evals
        ):
            import random

            rng = random.Random(kwargs.get("seed", 42))
            combinations = rng.sample(combinations, max_evals)
            logger.info(
                f"Random search sampled {len(combinations)} combinations from parameter space..."
            )
        else:
            logger.info(
                f"Starting search over {len(combinations)} combinations (objective: {objective})..."
            )

        best_score = -float("inf")
        best_params = {}
        all_results = []

        for combo in combinations:
            param_dict = dict(zip(keys, combo, strict=False))
            try:
                engine = self.create_engine_with_params(param_dict)
                res = engine.run(funds)
                score = self._get_objective_score(res, objective)
            except Exception as e:
                logger.warning(
                    f"Optimization simulation failed for params {param_dict}: {e}"
                )
                score = -999.0
                res = None

            record = {
                "params": param_dict,
                "score": score,
                "return_pct": res.total_return_pct if res else -999.0,
                "sharpe": res.sharpe_ratio if res else -999.0,
                "sharpe_ratio": res.sharpe_ratio if res else -999.0,
                "sortino": getattr(res, "sortino_ratio", -999.0) if res else -999.0,
                "calmar": getattr(res, "calmar_ratio", -999.0) if res else -999.0,
                "max_dd_pct": res.max_drawdown_pct if res else 999.0,
                "max_drawdown_pct": res.max_drawdown_pct if res else 999.0,
            }
            all_results.append(record)

            if score > best_score:
                best_score = score
                best_params = param_dict

        exec_time = time.time() - start_time
        logger.info(
            f"Search completed in {exec_time:.2f}s. Best score ({objective}): {best_score:.4f}"
        )

        # Sort results descending by score
        all_results.sort(key=lambda x: float(cast(Any, x["score"])), reverse=True)

        # Validate Top Candidates with P-Value (Monte Carlo) and Stability Analysis
        top_candidates = []
        top_n = min(kwargs.get("top_n", 5), len(all_results))
        if top_n > 0:
            from src.backtest.monte_carlo import MonteCarloValidator

            mc_validator = MonteCarloValidator(n_simulations=100, seed=42)

            for i in range(top_n):
                cand = copy.deepcopy(all_results[i])
                try:
                    eng = self.create_engine_with_params(
                        cast(dict[str, Any], cand["params"])
                    )
                    res = eng.run(funds)
                    mc_res = mc_validator.shuffle_trades(res)
                    cand["p_value"] = mc_res.p_value
                    cand["is_statistically_significant"] = (
                        mc_res.is_statistically_significant
                    )

                    # Quick stability check vs neighbor variations
                    max_dd_limit = (
                        getattr(self.config.portfolio, "max_drawdown_limit", 50.0)
                        if self.config and hasattr(self.config, "portfolio")
                        else 50.0
                    )
                    if max_dd_limit <= 0:
                        max_dd_limit = 50.0
                    cand_max_dd = float(cast(Any, cand.get("max_dd_pct", 0.0)))
                    stab_score = max(
                        0.0,
                        min(1.0, 1.0 - (cand_max_dd / max_dd_limit)),
                    )
                    cand["stability_score"] = round(stab_score, 2)
                except Exception:
                    cand["p_value"] = 1.0
                    cand["is_statistically_significant"] = False
                    cand["stability_score"] = 0.0
                top_candidates.append(cand)

        top_p_value = (
            float(cast(Any, top_candidates[0]["p_value"])) if top_candidates else None
        )
        top_sig = (
            bool(top_candidates[0]["is_statistically_significant"])
            if top_candidates
            else None
        )
        top_stab = (
            float(cast(Any, top_candidates[0]["stability_score"]))
            if top_candidates
            else None
        )

        return OptimizationResult(
            best_params=best_params,
            best_score=float(best_score),
            objective=objective,
            method=method,
            total_combinations_tested=len(combinations),
            execution_time_seconds=exec_time,
            all_results=all_results,
            top_candidates=top_candidates,
            p_value=top_p_value,
            is_statistically_significant=top_sig,
            stability_score=top_stab,
        )

    def _run_bayesian_optimization(
        self,
        funds: list[str],
        param_grid: dict[str, list[Any]],
        objective: str,
        max_evals: int,
    ) -> OptimizationResult:
        import time

        import optuna
        from optuna.samplers import TPESampler

        start_time = time.time()
        filtered_param_grid = {k: v for k, v in param_grid.items() if v}

        optuna.logging.set_verbosity(optuna.logging.WARNING)

        all_results = []

        def optuna_objective(trial: optuna.Trial) -> float:
            param_dict: dict[str, typing.Any] = {}
            for k, v_list in filtered_param_grid.items():
                if all(isinstance(x, int) for x in v_list):
                    param_dict[k] = trial.suggest_int(k, min(v_list), max(v_list))
                elif all(isinstance(x, float) for x in v_list):
                    param_dict[k] = trial.suggest_float(k, min(v_list), max(v_list))
                else:
                    param_dict[k] = trial.suggest_categorical(k, v_list)

            try:
                engine = self.create_engine_with_params(param_dict)
                res = engine.run(funds)
                score = self._get_objective_score(res, objective)
            except Exception as e:
                logger.warning(
                    f"Optimization simulation failed for params {param_dict}: {e}"
                )
                score = -999.0
                res = None

            record = {
                "params": param_dict,
                "score": score,
                "return_pct": res.total_return_pct if res else -999.0,
                "sharpe": res.sharpe_ratio if res else -999.0,
                "sharpe_ratio": res.sharpe_ratio if res else -999.0,
                "sortino": getattr(res, "sortino_ratio", -999.0) if res else -999.0,
                "calmar": getattr(res, "calmar_ratio", -999.0) if res else -999.0,
                "max_dd_pct": res.max_drawdown_pct if res else 999.0,
                "max_drawdown_pct": res.max_drawdown_pct if res else 999.0,
            }
            all_results.append(record)
            return score

        study = optuna.create_study(direction="maximize", sampler=TPESampler(seed=42))
        logger.info(
            f"Starting Bayesian Optimization over {max_evals} trials (objective: {objective})..."
        )
        study.optimize(optuna_objective, n_trials=max_evals)

        exec_time = time.time() - start_time

        import typing

        all_results_sorted = sorted(
            all_results,
            key=lambda x: float(typing.cast(typing.Any, x).get("score", 0.0)),
            reverse=True,
        )
        top_candidates = all_results_sorted[:5]

        return OptimizationResult(
            best_params=study.best_params,
            best_score=float(study.best_value),
            objective=objective,
            method="bayesian",
            total_combinations_tested=max_evals,
            execution_time_seconds=exec_time,
            all_results=all_results_sorted,
            top_candidates=top_candidates,
            p_value=None,
            is_statistically_significant=None,
            stability_score=None,
        )

    def parameter_stability(
        self,
        funds: list[str],
        param_grid: dict[str, list[Any]],
        objective: str = "sharpe",
    ) -> StabilityReport:
        """
        Analyze parameter stability around optimal values to detect overfitting.

        Methodology:
        1. Finds best parameters via grid search.
        2. For each parameter, varies its value across candidates while holding others at best values.
        3. Measures sensitivity as Coefficient of Variation (std_dev / |mean|) of scores.
        """
        opt_res = self.optimize(funds, param_grid, method="grid", objective=objective)
        best_params = opt_res.best_params

        if not best_params:
            return StabilityReport(
                best_params={},
                parameter_sensitivity={},
                is_stable=False,
                stability_score=0.0,
                recommendations=["Optimization failed; no best parameters found."],
            )

        sensitivity = {}
        recommendations = []

        for p_name, candidate_values in param_grid.items():
            if len(candidate_values) <= 1:
                sensitivity[p_name] = 0.0
                continue

            scores = []
            for val in candidate_values:
                test_params = copy.deepcopy(best_params)
                test_params[p_name] = val
                try:
                    engine = self.create_engine_with_params(test_params)
                    res = engine.run(funds)
                    scores.append(self._get_objective_score(res, objective))
                except Exception:
                    scores.append(-999.0)

            valid_scores = [s for s in scores if s > -900.0]
            if not valid_scores:
                sensitivity[p_name] = 1.0
                continue

            mean_score = np.mean(valid_scores)
            std_score = np.std(valid_scores)

            sens = float(std_score / abs(mean_score)) if abs(mean_score) > 1e-8 else 0.0
            sensitivity[p_name] = sens

            if sens > 0.3:
                recommendations.append(
                    f"Parameter '{p_name}' shows high sensitivity ({sens:.2f}). "
                    f"The optimal value ({best_params.get(p_name)}) may be overfitted; "
                    "consider widening ranges or using a more conservative setting."
                )

        avg_sens = float(np.mean(list(sensitivity.values()))) if sensitivity else 0.0
        stability_score = max(0.0, min(1.0, 1.0 - avg_sens))
        is_stable = stability_score >= 0.5

        if not recommendations:
            recommendations.append(
                "All tested parameters demonstrate good stability around optimal values."
            )

        return StabilityReport(
            best_params=best_params,
            parameter_sensitivity=sensitivity,
            is_stable=is_stable,
            stability_score=float(stability_score),
            recommendations=recommendations,
        )
