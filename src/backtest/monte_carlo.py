import copy
import logging
import typing
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast

import numpy as np
import numpy.typing as npt

if TYPE_CHECKING:
    from src.backtest.data_loader import HistoricalDataLoader
    from src.backtest.engine import BacktestEngine
    from src.signals.ports import StoragePort

from src.backtest.metrics import PerformanceMetrics
from src.backtest.models import BacktestResult, MonteCarloResult

logger = logging.getLogger(__name__)


class NoisyDataLoader:
    """Wraps a HistoricalDataLoader and injects Gaussian noise into historical prices."""

    def __init__(
        self, base_loader: "HistoricalDataLoader", noise_std: float, seed: int
    ) -> None:
        self.base_loader = base_loader
        self.noise_std = noise_std
        self.seed = seed
        self._rng = np.random.RandomState(seed)
        self._price_cache: dict[tuple[str, date], Decimal] = {}

    def __getattr__(self, name: str) -> Any:
        return getattr(self.base_loader, name)

    def load_data(self, start_date: date, end_date: date, funds: list[str]) -> None:
        """Delegate load_data to base loader."""
        self.base_loader.load_data(start_date, end_date, funds)

    def get_price(self, asset_code: str, as_of_date: date) -> Decimal | None:
        """Get price with Gaussian noise perturbation injected."""
        clean_p = self.base_loader.get_price(asset_code, as_of_date)
        if clean_p is None:
            return None
        clean_val = float(clean_p)
        if clean_val <= 0 or self.noise_std <= 0:
            return clean_p

        cache_key = (asset_code, as_of_date)
        if cache_key in self._price_cache:
            return self._price_cache[cache_key]

        noisy_val = max(0.01, clean_val * (1.0 + self._rng.normal(0.0, self.noise_std)))
        noisy_p = Decimal(str(round(noisy_val, 4)))
        self._price_cache[cache_key] = noisy_p
        return noisy_p


class MonteCarloValidator:
    """
    Monte Carlo simulation validator for testing strategy robustness against overfitting.

    Methods:
    1. Trade / Daily Return Shuffling: Permutes historical returns without replacement to evaluate sequence luck.
    2. Bootstrap Returns: Samples historical daily returns with replacement to generate synthetic equity distributions.
    3. Noise Injection: Perturbs historical prices with Gaussian noise to test strategy sensitivity to data precision.
    """

    def __init__(
        self, n_simulations: int = 1000, confidence_level: float = 0.95, seed: int = 42
    ):
        self.n_simulations = n_simulations
        self.confidence_level = confidence_level
        self.seed = seed
        self._rng = np.random.RandomState(seed)

    def _extract_daily_returns(self, res: BacktestResult) -> npt.NDArray[Any]:
        if not res.daily_snapshots or len(res.daily_snapshots) < 2:
            return np.array([])

        vals = [float(s.total_value) for s in res.daily_snapshots]
        returns = []
        for i in range(1, len(vals)):
            if vals[i - 1] > 0:
                returns.append((vals[i] - vals[i - 1]) / vals[i - 1])
            else:
                returns.append(0.0)
        return np.array(returns)

    def _compute_result(
        self,
        method: str,
        orig_ret: float,
        orig_sharpe: float,
        orig_dd: float,
        sim_returns: list[float],
        sim_sharpes: list[float],
        sim_dds: list[float],
    ) -> MonteCarloResult:
        if not sim_returns:
            return MonteCarloResult(
                method=method,
                n_simulations=0,
                confidence_level=self.confidence_level,
                original_return_pct=float(orig_ret),
                original_sharpe=float(orig_sharpe),
                original_max_dd_pct=float(orig_dd),
                return_ci_lower=0.0,
                return_ci_upper=0.0,
                return_median=0.0,
                max_dd_ci_upper=0.0,
                sharpe_ci_lower=0.0,
                sharpe_ci_upper=0.0,
                p_value=1.0,
                is_statistically_significant=False,
            )

        alpha = 1.0 - self.confidence_level
        lower_pct = (alpha / 2.0) * 100
        upper_pct = (1.0 - alpha / 2.0) * 100

        ret_lower = float(np.percentile(sim_returns, lower_pct))
        ret_upper = float(np.percentile(sim_returns, upper_pct))
        ret_med = float(np.median(sim_returns))

        sharpe_lower = float(np.percentile(sim_sharpes, lower_pct))
        sharpe_upper = float(np.percentile(sim_sharpes, upper_pct))

        dd_upper = float(np.percentile(sim_dds, upper_pct))

        if method == "trade_shuffling":
            # In shuffling, test probability that a random sequence permutation yields equal or better Sharpe ratio
            worse_sharpe_count = sum(1 for s in sim_sharpes if s >= orig_sharpe)
            p_val = float(worse_sharpe_count / max(1, len(sim_sharpes)))
        else:
            # In bootstrap and noise injection, test null hypothesis that strategy Sharpe ratio is <= 0
            non_pos_count = sum(1 for s in sim_sharpes if s <= 0.0)
            p_val = float(non_pos_count / max(1, len(sim_sharpes)))

        return MonteCarloResult(
            method=method,
            n_simulations=len(sim_returns),
            confidence_level=self.confidence_level,
            original_return_pct=float(orig_ret),
            original_sharpe=float(orig_sharpe),
            original_max_dd_pct=float(orig_dd),
            return_ci_lower=ret_lower,
            return_ci_upper=ret_upper,
            return_median=ret_med,
            max_dd_ci_upper=dd_upper,
            sharpe_ci_lower=sharpe_lower,
            sharpe_ci_upper=sharpe_upper,
            p_value=p_val,
            is_statistically_significant=(p_val < 0.05),
        )

    def validate(
        self,
        original_result: BacktestResult,
        method: str = "trade_shuffling",
        **kwargs: Any,
    ) -> MonteCarloResult:
        """Run Monte Carlo validation on a backtest result."""
        if method == "bootstrap":
            return self.bootstrap_returns(original_result)
        return self.shuffle_trades(original_result)

    def _run_return_sampling_simulation(
        self,
        method_name: str,
        res: BacktestResult,
        sampling_fn: typing.Callable[[npt.NDArray[Any]], npt.NDArray[Any]],
    ) -> MonteCarloResult:
        """Shared simulation loop for trade shuffling and return bootstrapping."""
        daily_returns = self._extract_daily_returns(res)
        orig_ret = float(res.total_return_pct)
        orig_sharpe = float(res.sharpe_ratio)
        orig_dd = float(res.max_drawdown_pct)

        if len(daily_returns) == 0:
            return self._compute_result(
                method_name, orig_ret, orig_sharpe, orig_dd, [], [], []
            )

        v0 = (
            float(res.config.initial_capital)
            if res.config.initial_capital > 0
            else 10000.0
        )
        rf_rate = res.config.risk_free_rate

        sim_returns = []
        sim_sharpes = []
        sim_dds = []

        for _ in range(self.n_simulations):
            sampled_r = sampling_fn(daily_returns)
            e_sim = v0 * np.concatenate(([1.0], np.cumprod(1.0 + sampled_r)))

            ret_pct = ((e_sim[-1] - v0) / v0) * 100.0
            sharpe = PerformanceMetrics.sharpe_ratio(sampled_r, rf_rate)
            dd_dict = PerformanceMetrics.max_drawdown(e_sim)
            dd_pct = dd_dict["max_drawdown"] * 100.0

            sim_returns.append(float(ret_pct))
            sim_sharpes.append(float(sharpe))
            sim_dds.append(float(dd_pct))

        return self._compute_result(
            method_name,
            orig_ret,
            orig_sharpe,
            orig_dd,
            sim_returns,
            sim_sharpes,
            sim_dds,
        )

    def shuffle_trades(self, res: BacktestResult) -> MonteCarloResult:
        """
        Permute daily returns without replacement to evaluate sequence luck (impact of trade ordering on Max Drawdown / Sharpe).
        """
        return self._run_return_sampling_simulation(
            "trade_shuffling",
            res,
            lambda dr: self._rng.permutation(dr),
        )

    def _stationary_block_bootstrap_sample(
        self, daily_returns: npt.NDArray[Any], expected_block_length: int | None = None
    ) -> npt.NDArray[Any]:
        """Politis & Romano (1994) Stationary Block Bootstrap (ADR 0025 / Ticket #31).

        Generates pseudo-histories preserving temporal autocorrelation, ARCH/GARCH volatility
        clustering, and fat-tailed distribution dynamics via geometric block lengths.
        """
        n = len(daily_returns)
        if n < 2:
            return np.array(daily_returns, copy=True)

        if expected_block_length is None:
            # Calibrate expected block length: L = max(5, floor(N^(1/3)))
            l_block = max(5, int(n ** (1.0 / 3.0)))
        else:
            l_block = max(1, expected_block_length)

        p = 1.0 / float(l_block)

        idx = np.empty(n, dtype=np.int64)
        idx[0] = self._rng.randint(0, n)

        u = self._rng.uniform(0.0, 1.0, size=n - 1)
        rand_idx = self._rng.randint(0, n, size=n - 1)

        for k in range(1, n):
            if u[k - 1] < p:
                idx[k] = rand_idx[k - 1]
            else:
                idx[k] = (idx[k - 1] + 1) % n

        return daily_returns[idx]

    def bootstrap_returns(
        self, res: BacktestResult, expected_block_length: int | None = None
    ) -> MonteCarloResult:
        """Politis & Romano (1994) Stationary Block Bootstrap.

        Samples contiguous random blocks of returns to preserve empirical autocorrelation
        and volatility clustering across synthetic equity distributions.
        """
        return self._run_return_sampling_simulation(
            "bootstrap",
            res,
            lambda dr: self._stationary_block_bootstrap_sample(
                dr, expected_block_length=expected_block_length
            ),
        )

    def noise_injection(
        self,
        engine: "BacktestEngine",
        funds: list[str],
        noise_pct: float = 0.5,
        n_sims: int | None = None,
    ) -> MonteCarloResult:
        """
        Inject Gaussian noise into historical price series and re-run backtest simulation to test sensitivity to data precision.
        """
        # Run original clean simulation first
        orig_res = engine.run(funds)
        orig_ret = float(orig_res.total_return_pct)
        orig_sharpe = float(orig_res.sharpe_ratio)
        orig_dd = float(orig_res.max_drawdown_pct)

        # Default to 50 simulations for full engine runs if not explicitly overridden
        sim_count = n_sims if n_sims is not None else min(50, self.n_simulations)

        # Convert percentage (0.5%) to decimal ratio (0.005)
        noise_std = noise_pct / 100.0 if noise_pct > 0.1 else noise_pct

        sim_returns = []
        sim_sharpes = []
        sim_dds = []

        from src.backtest.engine import BacktestEngine
        from src.portfolio.allocator import PortfolioAllocator
        from src.signals.engine import SignalEngine

        for i in range(sim_count):
            noisy_loader = NoisyDataLoader(
                engine.data_loader, noise_std=noise_std, seed=self.seed + i
            )
            new_config = engine.config.model_copy(deep=True)
            new_app_config = copy.deepcopy(engine.app_config)

            # Recreate stateless components
            new_signal_engine = SignalEngine(
                rules=engine.signal_engine._rules,
                storage=cast(
                    "StoragePort", getattr(engine.signal_engine, "_storage", None)
                ),
            )
            new_allocator = PortfolioAllocator()

            sim_engine = BacktestEngine(
                config=new_config,
                data_loader=cast("HistoricalDataLoader", noisy_loader),
                signal_engine=new_signal_engine,
                allocator=new_allocator,
                app_config=new_app_config,
            )

            try:
                res = sim_engine.run(funds)
                sim_returns.append(float(res.total_return_pct))
                sim_sharpes.append(float(res.sharpe_ratio))
                sim_dds.append(float(res.max_drawdown_pct))
            except Exception as e:
                logger.warning(f"Noise injection simulation {i} failed: {e}")

        return self._compute_result(
            "noise_injection",
            orig_ret,
            orig_sharpe,
            orig_dd,
            sim_returns,
            sim_sharpes,
            sim_dds,
        )
