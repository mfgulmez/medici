import typing
from typing import Any

import numpy as np
import numpy.typing as npt


class PerformanceMetrics:
    """
    Comprehensive performance metrics library for Turkish market investment backtesting.
    All calculations use numpy for efficiency and handle edge cases like empty arrays,
    zero volatility, single data points, and NaN values.
    """

    @staticmethod
    def _to_daily_rate(
        annual_rate: float | npt.NDArray[Any] | list[float], periods: int = 252
    ) -> Any:
        """Convert annual rate to daily rate using compounding (supports scalar or 1D array)."""
        if isinstance(annual_rate, (np.ndarray, list)):
            arr = np.asarray(annual_rate, dtype=float)
            return (1.0 + arr) ** (1.0 / periods) - 1.0
        return float((1.0 + float(annual_rate)) ** (1.0 / periods) - 1.0)

    @staticmethod
    def sharpe_ratio(
        returns: npt.NDArray[Any] | list[float],
        risk_free_rate: float | npt.NDArray[Any] | list[float] = 0.0,
        periods: int = 252,
    ) -> float:
        """
        Annualized Sharpe Ratio: (mean(excess_returns) / std(excess_returns)) * sqrt(periods)
        Supports scalar risk_free_rate or aligned 1D array/series.
        """
        arr_returns = np.asarray(returns, dtype=float)
        if arr_returns.size < 2 or np.all(np.isnan(arr_returns)):
            return 0.0

        clean_mask = ~np.isnan(arr_returns)
        clean_returns = arr_returns[clean_mask]

        if isinstance(risk_free_rate, (np.ndarray, list)):
            arr_rf = np.asarray(risk_free_rate, dtype=float)
            if arr_rf.size == arr_returns.size:
                clean_rf = arr_rf[clean_mask]
            else:
                clean_rf = arr_rf
            daily_rfr = PerformanceMetrics._to_daily_rate(clean_rf, periods)
        else:
            daily_rfr = PerformanceMetrics._to_daily_rate(risk_free_rate, periods)

        excess_returns = clean_returns - daily_rfr

        std = np.std(excess_returns, ddof=1)
        if std < 1e-8 or np.isnan(std):
            return 0.0

        return float((np.mean(excess_returns) / std) * np.sqrt(periods))

    @staticmethod
    def sortino_ratio(
        returns: npt.NDArray[Any] | list[float],
        risk_free_rate: float | npt.NDArray[Any] | list[float] = 0.0,
        periods: int = 252,
    ) -> float:
        """
        Annualized Sortino Ratio: Uses downside deviation only.
        Supports scalar risk_free_rate or aligned 1D array/series.
        """
        arr_returns = np.asarray(returns, dtype=float)
        if arr_returns.size < 2 or np.all(np.isnan(arr_returns)):
            return 0.0

        clean_mask = ~np.isnan(arr_returns)
        clean_returns = arr_returns[clean_mask]

        if isinstance(risk_free_rate, (np.ndarray, list)):
            arr_rf = np.asarray(risk_free_rate, dtype=float)
            if arr_rf.size == arr_returns.size:
                clean_rf = arr_rf[clean_mask]
            else:
                clean_rf = arr_rf
            daily_rfr = PerformanceMetrics._to_daily_rate(clean_rf, periods)
        else:
            daily_rfr = PerformanceMetrics._to_daily_rate(risk_free_rate, periods)

        excess_returns = clean_returns - daily_rfr

        downside = np.minimum(0.0, excess_returns)
        downside_std = np.sqrt(np.mean(downside**2))
        if downside_std < 1e-8:
            return 0.0

        return float((np.mean(excess_returns) / downside_std) * np.sqrt(periods))

    @staticmethod
    def calmar_ratio(total_return: float, max_drawdown: float, years: float) -> float:
        """
        Calmar Ratio: Annualized return / max drawdown
        """
        if years <= 0 or max_drawdown <= 0 or np.isnan(max_drawdown):
            return 0.0

        annualized_return = float((1.0 + total_return) ** (1.0 / years) - 1.0)
        return float(annualized_return / max_drawdown)

    @staticmethod
    def max_drawdown(equity_curve: npt.NDArray[Any]) -> dict[typing.Any, typing.Any]:
        """
        Calculate maximum drawdown and its duration.
        """
        if equity_curve.size < 2 or np.all(np.isnan(equity_curve)):
            return {
                "max_drawdown": 0.0,
                "peak_idx": 0,
                "trough_idx": 0,
                "recovery_idx": None,
                "duration_days": None,
                "recovery_days": None,
            }

        clean_curve = np.where(np.isnan(equity_curve), 0, equity_curve)
        if clean_curve[0] == 0 and np.all(clean_curve == 0):
            return {
                "max_drawdown": 0.0,
                "peak_idx": 0,
                "trough_idx": 0,
                "recovery_idx": None,
                "duration_days": None,
                "recovery_days": None,
            }

        peaks = np.maximum.accumulate(clean_curve)
        with np.errstate(divide="ignore", invalid="ignore"):
            drawdowns = np.where(peaks > 0, (peaks - clean_curve) / peaks, 0.0)

        trough_idx = np.argmax(drawdowns)
        max_dd = drawdowns[trough_idx]

        if max_dd == 0:
            return {
                "max_drawdown": 0.0,
                "peak_idx": 0,
                "trough_idx": 0,
                "recovery_idx": None,
                "duration_days": 0,
                "recovery_days": 0,
            }

        peak_idx = np.argmax(clean_curve[: trough_idx + 1])

        recovery_idx = None
        duration_days = None
        recovery_days = None
        for i in range(trough_idx + 1, len(clean_curve)):
            if clean_curve[i] >= clean_curve[peak_idx]:
                recovery_idx = i
                duration_days = i - peak_idx
                recovery_days = i - trough_idx
                break

        if recovery_idx is None:
            duration_days = len(clean_curve) - 1 - peak_idx

        return {
            "max_drawdown": float(max_dd),
            "peak_idx": int(peak_idx),
            "trough_idx": int(trough_idx),
            "recovery_idx": int(recovery_idx) if recovery_idx is not None else None,
            "duration_days": int(duration_days) if duration_days is not None else None,
            "recovery_days": int(recovery_days) if recovery_days is not None else None,
        }

    @staticmethod
    def alpha_beta(
        returns: npt.NDArray[Any],
        benchmark_returns: npt.NDArray[Any],
        risk_free_rate: float | npt.NDArray[Any] | list[float] = 0.0,
        periods: int = 252,
    ) -> dict[typing.Any, typing.Any]:
        """
        Calculate Alpha (Annualized) and Beta using CAPM regression.
        """
        if (
            returns.size < 2
            or benchmark_returns.size < 2
            or returns.size != benchmark_returns.size
        ):
            return {"alpha": 0.0, "beta": 0.0, "r_squared": 0.0}

        mask = ~(np.isnan(returns) | np.isnan(benchmark_returns))
        clean_ret = returns[mask]
        clean_bench = benchmark_returns[mask]

        if clean_ret.size < 2:
            return {"alpha": 0.0, "beta": 0.0, "r_squared": 0.0}

        if isinstance(risk_free_rate, (np.ndarray, list)):
            arr_rf = np.asarray(risk_free_rate, dtype=float)
            if arr_rf.size == returns.size:
                clean_rf = arr_rf[mask]
            else:
                clean_rf = arr_rf
            daily_rfr = PerformanceMetrics._to_daily_rate(clean_rf, periods)
        else:
            daily_rfr = PerformanceMetrics._to_daily_rate(risk_free_rate, periods)

        y = clean_ret - daily_rfr
        x = clean_bench - daily_rfr

        cov_matrix = np.cov(x, y)
        if cov_matrix[0, 0] == 0:
            return {"alpha": 0.0, "beta": 0.0, "r_squared": 0.0}

        beta = cov_matrix[0, 1] / cov_matrix[0, 0]
        daily_alpha = np.mean(y) - beta * np.mean(x)
        annual_alpha = daily_alpha * periods

        with np.errstate(divide="ignore", invalid="ignore"):
            corr_mat = np.corrcoef(x, y)
            correlation = corr_mat[0, 1] if corr_mat.shape == (2, 2) else np.nan
        r_squared = correlation**2 if not np.isnan(correlation) else 0.0

        return {
            "alpha": float(annual_alpha),
            "beta": float(beta),
            "r_squared": float(r_squared),
        }

    @staticmethod
    def information_ratio(
        returns: npt.NDArray[Any], benchmark_returns: npt.NDArray[Any]
    ) -> float:
        """
        Information Ratio: mean(active_returns) / std(active_returns)
        """
        if (
            returns.size < 2
            or benchmark_returns.size < 2
            or returns.size != benchmark_returns.size
        ):
            return 0.0

        mask = ~(np.isnan(returns) | np.isnan(benchmark_returns))
        active_returns = returns[mask] - benchmark_returns[mask]

        if active_returns.size < 2:
            return 0.0

        std = np.std(active_returns, ddof=1)
        if std == 0 or np.isnan(std):
            return 0.0

        return float(np.mean(active_returns) / std)

    @staticmethod
    def tracking_error(
        returns: npt.NDArray[Any],
        benchmark_returns: npt.NDArray[Any],
        periods: int = 252,
    ) -> float:
        """
        Tracking Error: Annualized std of active returns
        """
        if (
            returns.size < 2
            or benchmark_returns.size < 2
            or returns.size != benchmark_returns.size
        ):
            return 0.0

        mask = ~(np.isnan(returns) | np.isnan(benchmark_returns))
        active_returns = returns[mask] - benchmark_returns[mask]

        if active_returns.size < 2:
            return 0.0

        std = np.std(active_returns, ddof=1)
        if np.isnan(std):
            return 0.0

        return float(std * np.sqrt(periods))

    @staticmethod
    def value_at_risk(
        returns: npt.NDArray[Any], confidence: float = 0.95, method: str = "historical"
    ) -> float:
        """
        Calculate Value at Risk (VaR).
        """
        if returns.size == 0 or np.all(np.isnan(returns)):
            return 0.0

        clean_returns = returns[~np.isnan(returns)]
        if clean_returns.size == 0:
            return 0.0

        if method == "historical":
            return float(-np.percentile(clean_returns, (1 - confidence) * 100))
        elif method == "parametric":
            from scipy.stats import norm

            mean = np.mean(clean_returns)
            std = np.std(clean_returns, ddof=1) if clean_returns.size > 1 else 0
            return float(-(mean + norm.ppf(1 - confidence) * std))

        return 0.0

    @staticmethod
    def conditional_var(returns: npt.NDArray[Any], confidence: float = 0.95) -> float:
        """
        Expected Shortfall (CVaR): mean of returns below VaR threshold.
        """
        if returns.size == 0 or np.all(np.isnan(returns)):
            return 0.0

        clean_returns = returns[~np.isnan(returns)]
        if clean_returns.size == 0:
            return 0.0

        var = PerformanceMetrics.value_at_risk(clean_returns, confidence, "historical")
        tail_returns = clean_returns[clean_returns <= -var]

        if tail_returns.size == 0:
            return float(var)

        return float(-np.mean(tail_returns))

    @staticmethod
    def omega_ratio(returns: npt.NDArray[Any], threshold: float = 0.0) -> float:
        """
        Omega Ratio: Sum of returns above threshold / sum of returns below threshold
        """
        if returns.size == 0 or np.all(np.isnan(returns)):
            return 0.0

        clean_returns = returns[~np.isnan(returns)]
        excess = clean_returns - threshold

        positive_sum = np.sum(excess[excess > 0])
        negative_sum = -np.sum(excess[excess < 0])

        if negative_sum == 0:
            return float("inf") if positive_sum > 0 else 0.0

        return float(positive_sum / negative_sum)

    @staticmethod
    def profit_factor(trade_pnls: list[float]) -> float:
        """
        Profit Factor: Gross profit / gross loss
        """
        if not trade_pnls:
            return 0.0

        pnls = np.array(trade_pnls)
        gross_profit = np.sum(pnls[pnls > 0])
        gross_loss = -np.sum(pnls[pnls < 0])

        if gross_loss == 0:
            return float("inf") if gross_profit > 0 else 0.0

        return float(gross_profit / gross_loss)

    @staticmethod
    def win_rate(trade_pnls: list[float]) -> dict[typing.Any, typing.Any]:
        """
        Calculate win rate and average win/loss.
        """
        if not trade_pnls:
            return {
                "win_rate": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0,
                "win_loss_ratio": 0.0,
                "total_trades": 0,
            }

        pnls = np.array(trade_pnls)
        wins = pnls[pnls > 0]
        losses = pnls[pnls <= 0]

        win_rate = len(wins) / len(pnls)
        avg_win = np.mean(wins) if len(wins) > 0 else 0.0
        avg_loss = np.mean(losses) if len(losses) > 0 else 0.0

        win_loss_ratio = (
            abs(avg_win / avg_loss)
            if avg_loss != 0
            else float("inf")
            if avg_win > 0
            else 0.0
        )

        return {
            "win_rate": float(win_rate),
            "avg_win": float(avg_win),
            "avg_loss": float(avg_loss),
            "win_loss_ratio": float(win_loss_ratio),
            "total_trades": len(pnls),
        }

    @staticmethod
    def expectancy(trade_pnls: list[float]) -> float:
        """
        Expectancy: (win_rate * avg_win) - (loss_rate * abs(avg_loss))
        """
        stats = PerformanceMetrics.win_rate(trade_pnls)
        if stats["total_trades"] == 0:
            return 0.0

        loss_rate = 1.0 - stats["win_rate"]
        return float(
            (stats["win_rate"] * stats["avg_win"])
            - (loss_rate * abs(stats["avg_loss"]))
        )

    @staticmethod
    def max_consecutive(trade_pnls: list[float]) -> dict[typing.Any, typing.Any]:
        """
        Calculate maximum consecutive wins and losses.
        """
        if not trade_pnls:
            return {"max_consecutive_wins": 0, "max_consecutive_losses": 0}

        max_wins = 0
        max_losses = 0
        current_wins = 0
        current_losses = 0

        for pnl in trade_pnls:
            if pnl > 0:
                current_wins += 1
                current_losses = 0
                max_wins = max(max_wins, current_wins)
            else:
                current_losses += 1
                current_wins = 0
                max_losses = max(max_losses, current_losses)

        return {"max_consecutive_wins": max_wins, "max_consecutive_losses": max_losses}

    @staticmethod
    def rolling_sharpe(
        returns: npt.NDArray[Any] | list[float],
        risk_free_rate: float | npt.NDArray[Any] | list[float] = 0.425,
        window: int = 63,
        periods: int = 252,
    ) -> npt.NDArray[Any]:
        """
        Calculate rolling annualized Sharpe ratio series.
        Window defaults to 63 trading days (~3 months).
        """
        arr_returns = np.asarray(returns, dtype=float)
        if arr_returns.size < window:
            return np.zeros_like(arr_returns)

        if isinstance(risk_free_rate, (np.ndarray, list)):
            arr_rf = np.asarray(risk_free_rate, dtype=float)
            if arr_rf.size == arr_returns.size:
                daily_rfr = PerformanceMetrics._to_daily_rate(arr_rf, periods)
            else:
                daily_rfr = PerformanceMetrics._to_daily_rate(
                    arr_rf[: len(arr_returns)], periods
                )
        else:
            daily_rfr = PerformanceMetrics._to_daily_rate(risk_free_rate, periods)

        excess = np.where(np.isnan(arr_returns), 0.0, arr_returns) - daily_rfr

        rolling_res = np.zeros(len(arr_returns))
        for i in range(window - 1, len(arr_returns)):
            slice_r = excess[i - window + 1 : i + 1]
            std = np.std(slice_r, ddof=1)
            if std > 1e-8:
                rolling_res[i] = (np.mean(slice_r) / std) * np.sqrt(periods)
            else:
                rolling_res[i] = 0.0
        return rolling_res

    @staticmethod
    def rolling_beta(
        returns: npt.NDArray[Any], benchmark_returns: npt.NDArray[Any], window: int = 63
    ) -> npt.NDArray[Any]:
        """
        Calculate rolling Beta relative to benchmark.
        Window defaults to 63 trading days.
        """
        n = min(len(returns), len(benchmark_returns))
        if n < window:
            return np.zeros(n)

        r = np.where(np.isnan(returns[:n]), 0.0, returns[:n])
        bm = np.where(np.isnan(benchmark_returns[:n]), 0.0, benchmark_returns[:n])

        rolling_res = np.zeros(n)
        for i in range(window - 1, n):
            slice_r = r[i - window + 1 : i + 1]
            slice_bm = bm[i - window + 1 : i + 1]
            var_bm = np.var(slice_bm, ddof=1)
            if var_bm > 1e-8:
                cov = np.cov(slice_r, slice_bm)[0, 1]
                rolling_res[i] = cov / var_bm
            else:
                rolling_res[i] = 1.0
        return rolling_res

    @staticmethod
    def rolling_drawdown(equity_curve: npt.NDArray[Any]) -> npt.NDArray[Any]:
        """
        Calculate instantaneous drawdown percentage series for underwater charts.
        Returns array of negative percentage values (e.g., -5.2 for -5.2% DD).
        """
        if equity_curve.size < 1 or np.all(np.isnan(equity_curve)):
            return np.zeros_like(equity_curve)

        clean = np.where(np.isnan(equity_curve), 0.0, equity_curve)
        peaks = np.maximum.accumulate(clean)

        with np.errstate(divide="ignore", invalid="ignore"):
            dd_pct = np.where(peaks > 0, ((clean - peaks) / peaks) * 100.0, 0.0)
        return dd_pct

    @staticmethod
    def return_distribution(returns: npt.NDArray[Any]) -> dict[str, float]:
        """
        Calculate return distribution statistics (skewness, kurtosis, percentiles, std).
        """
        if returns.size < 4 or np.all(np.isnan(returns)):
            return {
                "mean": 0.0,
                "std": 0.0,
                "skewness": 0.0,
                "kurtosis": 0.0,
                "p5": 0.0,
                "p95": 0.0,
            }

        clean = returns[~np.isnan(returns)]
        mean = float(np.mean(clean))
        std = float(np.std(clean, ddof=1))

        # Calculate skewness and kurtosis
        if std > 1e-8:
            z = (clean - mean) / std
            skewness = float(np.mean(z**3))
            kurtosis = float(np.mean(z**4) - 3.0)  # Excess kurtosis
        else:
            skewness = 0.0
            kurtosis = 0.0

        return {
            "mean": mean,
            "std": std,
            "skewness": round(skewness, 4),
            "kurtosis": round(kurtosis, 4),
            "p5": float(np.percentile(clean, 5)),
            "p95": float(np.percentile(clean, 95)),
        }

    @staticmethod
    def trade_analytics(
        trade_records: list[typing.Any],
    ) -> dict[typing.Any, typing.Any]:
        """
        Advanced trade-level analytics from a list of TradeRecord objects.
        Computes average holding duration, best/worst trade PnL, asset breakdown.
        """
        if not trade_records:
            return {
                "total_trades": 0,
                "avg_trade_pnl": 0.0,
                "best_trade_pnl": 0.0,
                "worst_trade_pnl": 0.0,
                "avg_hold_days": 0.0,
                "asset_breakdown": {},
            }

        pnls = [
            float(t.pnl)
            for t in trade_records
            if hasattr(t, "pnl") and t.pnl is not None
        ]
        assets: dict[str, dict[str, typing.Any]] = {}

        for t in trade_records:
            ac = getattr(t, "asset_code", "UNKNOWN")
            if ac not in assets:
                assets[ac] = {"trades": 0, "total_pnl": 0.0, "buys": 0, "sells": 0}
            assets[ac]["trades"] += 1
            if getattr(t, "action", "") == "BUY":
                assets[ac]["buys"] += 1
            elif getattr(t, "action", "") == "SELL":
                assets[ac]["sells"] += 1
            if hasattr(t, "pnl") and t.pnl is not None:
                assets[ac]["total_pnl"] += float(t.pnl)

        avg_pnl = float(np.mean(pnls)) if pnls else 0.0
        best_pnl = float(np.max(pnls)) if pnls else 0.0
        worst_pnl = float(np.min(pnls)) if pnls else 0.0

        return {
            "total_trades": len(trade_records),
            "avg_trade_pnl": round(avg_pnl, 2),
            "best_trade_pnl": round(best_pnl, 2),
            "worst_trade_pnl": round(worst_pnl, 2),
            "asset_breakdown": assets,
        }

    @staticmethod
    def calculate_all(
        returns: npt.NDArray[Any],
        equity_curve: npt.NDArray[Any],
        benchmark_returns: npt.NDArray[Any],
        trade_pnls: list[float],
        risk_free_rate: float,
    ) -> dict[typing.Any, typing.Any]:
        """
        Convenience method that computes all metrics.
        """
        years = len(returns) / 252.0 if len(returns) > 0 else 0.0
        total_return = (
            (equity_curve[-1] / equity_curve[0]) - 1.0
            if (equity_curve.size > 0 and equity_curve[0] != 0)
            else 0.0
        )
        dd_stats = PerformanceMetrics.max_drawdown(equity_curve)

        return {
            "sharpe_ratio": PerformanceMetrics.sharpe_ratio(returns, risk_free_rate),
            "sortino_ratio": PerformanceMetrics.sortino_ratio(returns, risk_free_rate),
            "calmar_ratio": PerformanceMetrics.calmar_ratio(
                total_return, dd_stats["max_drawdown"], years
            ),
            "drawdown_stats": dd_stats,
            "alpha_beta": PerformanceMetrics.alpha_beta(
                returns, benchmark_returns, risk_free_rate
            ),
            "information_ratio": PerformanceMetrics.information_ratio(
                returns, benchmark_returns
            ),
            "tracking_error": PerformanceMetrics.tracking_error(
                returns, benchmark_returns
            ),
            "value_at_risk": PerformanceMetrics.value_at_risk(returns),
            "conditional_var": PerformanceMetrics.conditional_var(returns),
            "omega_ratio": PerformanceMetrics.omega_ratio(returns),
            "profit_factor": PerformanceMetrics.profit_factor(trade_pnls),
            "win_rate_stats": PerformanceMetrics.win_rate(trade_pnls),
            "expectancy": PerformanceMetrics.expectancy(trade_pnls),
            "consecutive_stats": PerformanceMetrics.max_consecutive(trade_pnls),
            "rolling_drawdown": PerformanceMetrics.rolling_drawdown(
                equity_curve
            ).tolist(),
            "return_distribution": PerformanceMetrics.return_distribution(returns),
        }

    @staticmethod
    def performance_attribution(
        initial_capital: float,
        final_value: float,
        trades: list[Any],
        daily_snapshots: list[Any],
        total_cash_interest: float = 0.0,
    ) -> dict[str, Any]:
        """
        Decomposes total portfolio return into:
        1. Pure Trading Return (Realized P&L + Unrealized MTM gains)
        2. Cash Yield Return (Overnight sweep interest)
        3. Tax Drag (Stopaj withholding tax vs gross trading profit)
        (ADR 0010 / Ticket 04)
        """
        total_realized_pnl = sum(
            float(getattr(t, "pnl", 0) or 0)
            for t in trades
            if getattr(t, "action", "") == "SELL"
            or getattr(t, "action", "") == "TradeAction.SELL"
        )
        total_stopaj = sum(float(getattr(t, "stopaj", 0) or 0) for t in trades)
        total_commission = sum(float(getattr(t, "commission", 0) or 0) for t in trades)

        gross_profit = total_realized_pnl + total_stopaj + total_commission
        tax_drag_pct = (
            (total_stopaj / gross_profit * 100.0) if gross_profit > 0 else 0.0
        )

        pure_trading_return_pct = (
            (
                (final_value - initial_capital - total_cash_interest)
                / initial_capital
                * 100.0
            )
            if initial_capital > 0
            else 0.0
        )
        cash_yield_return_pct = (
            (total_cash_interest / initial_capital * 100.0)
            if initial_capital > 0
            else 0.0
        )

        return {
            "pure_trading_return_pct": pure_trading_return_pct,
            "cash_yield_return_pct": cash_yield_return_pct,
            "total_stopaj_paid": total_stopaj,
            "total_commissions_paid": total_commission,
            "tax_drag_pct": tax_drag_pct,
        }

    @staticmethod
    def return_distribution_moments(
        returns: npt.NDArray[Any] | list[float],
    ) -> tuple[int, float, float, float, float]:
        """
        Calculates distribution moments for a daily returns array:
        Returns: (n_observations T, mean, variance, skewness gamma_3, kurtosis gamma_4)
        Kurtosis returned is standard Pearson kurtosis (normal distribution = 3.0).
        """
        from scipy import stats

        arr = np.asarray(returns, dtype=float)
        clean = arr[~np.isnan(arr)]
        T = int(clean.size)
        if T < 3:
            mean = float(np.mean(clean)) if T > 0 else 0.0
            return T, mean, 0.0, 0.0, 3.0

        mean = float(np.mean(clean))
        var = float(np.var(clean, ddof=1))
        if var < 1e-12:
            return T, mean, 0.0, 0.0, 3.0

        skew = float(stats.skew(clean, bias=False))
        kurt = float(stats.kurtosis(clean, fisher=False, bias=False))
        return T, mean, var, skew, kurt

    @staticmethod
    def probabilistic_sharpe_ratio(
        observed_sharpe: float,
        benchmark_sharpe: float = 0.0,
        n_observations: int = 252,
        skewness: float = 0.0,
        kurtosis: float = 3.0,
    ) -> float:
        """
        Computes Bailey & López de Prado (2014) Probabilistic Sharpe Ratio (PSR).
        Returns confidence probability in [0.0, 1.0].
        """
        from scipy import stats

        if n_observations <= 1:
            return 0.5

        sr = float(observed_sharpe)
        sr_star = float(benchmark_sharpe)
        T = float(n_observations)
        sk = float(skewness)
        kt = float(kurtosis)

        denom_sq = 1.0 - sk * sr + ((kt - 1.0) / 4.0) * (sr**2)
        if denom_sq <= 1e-8 or np.isnan(denom_sq):
            denom = 1e-4
        else:
            denom = np.sqrt(denom_sq)

        z = (sr - sr_star) * np.sqrt(T - 1.0) / denom
        psr = float(stats.norm.cdf(z))
        return float(np.clip(psr, 0.0, 1.0))

    @staticmethod
    def deflated_sharpe_ratio(
        observed_sharpe: float,
        all_trial_sharpes: list[float] | npt.NDArray[Any],
        n_observations: int = 252,
        skewness: float = 0.0,
        kurtosis: float = 3.0,
    ) -> tuple[float, float, float]:
        """
        Computes Bailey & López de Prado (2014) Deflated Sharpe Ratio (DSR).

        Returns:
            tuple of (dsr, sr0_hurdle, p_value)
            where dsr in [0.0, 1.0] and p_value = 1.0 - dsr.
        """
        from scipy import stats

        trials = np.asarray(all_trial_sharpes, dtype=float)
        clean_trials = trials[~np.isnan(trials)]
        K = int(clean_trials.size)

        if K <= 1:
            sr0 = 0.0
        else:
            std_sr = float(np.std(clean_trials, ddof=1))
            if std_sr < 1e-8 or np.isnan(std_sr):
                sr0 = 0.0
            else:
                gamma = 0.57721566490153286060  # Euler-Mascheroni constant
                e_val = np.e
                q1 = stats.norm.ppf(1.0 - 1.0 / K)
                q2 = stats.norm.ppf(1.0 - 1.0 / (K * e_val))
                sr0 = float(std_sr * ((1.0 - gamma) * q1 + gamma * q2))

        dsr = PerformanceMetrics.probabilistic_sharpe_ratio(
            observed_sharpe=observed_sharpe,
            benchmark_sharpe=sr0,
            n_observations=n_observations,
            skewness=skewness,
            kurtosis=kurtosis,
        )
        p_val = float(np.clip(1.0 - dsr, 0.0, 1.0))
        return dsr, sr0, p_val

    @staticmethod
    def plateau_breadth(
        scores: list[float] | npt.NDArray[Any],
        best_score: float,
        threshold_ratio: float = 0.5,
    ) -> float:
        """
        Measures proportion of parameter trials achieving >= threshold_ratio * best_score.
        """
        arr = np.asarray(scores, dtype=float)
        valid = arr[~np.isnan(arr) & (arr > -900.0)]
        if valid.size == 0:
            return 0.0

        if best_score > 0:
            threshold = threshold_ratio * best_score
            n_above = np.sum(valid >= threshold)
        else:
            n_above = np.sum(valid > 0.0)

        return float(round(float(n_above / valid.size), 4))

    @staticmethod
    def cliff_risk(stability_score: float | None) -> float:
        """
        Inverts neighborhood parameter stability score to parameter cliff risk.
        """
        if stability_score is None or np.isnan(stability_score):
            return 1.0
        return float(round(max(0.0, min(1.0, 1.0 - float(stability_score))), 2))

    @staticmethod
    def evaluate_production_gate(
        dsr_p_value: float | None,
        wfe: float | None,
        plateau_breadth: float | None,
        cliff_risk: float | None,
        trade_count: int,
    ) -> Any:
        """
        Evaluates 4 institutional statistical gates for live production deployment:
        Gate 1: Deflated Sharpe Ratio p-value < 0.05
        Gate 2: Walk-Forward Efficiency >= 0.50 (if WFE evaluated)
        Gate 3: Plateau Breadth >= 0.70 and Cliff Risk <= 0.20
        Gate 4: Trade count >= 30 sample sufficiency
        """
        from src.core.models import ProductionGateReport

        rejections = []

        dsr_val = 1.0 if dsr_p_value is None else float(dsr_p_value)
        dsr_passed = dsr_val < 0.05
        if not dsr_passed:
            rejections.append(
                f"DSR p-value ({dsr_val:.3f}) exceeds significance threshold (0.05)."
            )

        if wfe is not None:
            wfe_val = float(wfe)
            wfe_passed = wfe_val >= 0.50
            if not wfe_passed:
                rejections.append(
                    f"Walk-Forward Efficiency ({wfe_val:.2f}) below threshold (0.50)."
                )
        else:
            wfe_passed = True

        pb = 0.0 if plateau_breadth is None else float(plateau_breadth)
        cr = 1.0 if cliff_risk is None else float(cliff_risk)
        plateau_passed = pb >= 0.70
        cliff_passed = cr <= 0.20
        if not plateau_passed:
            rejections.append(
                f"Plateau breadth ({pb:.2f}) below robustness threshold (0.70)."
            )
        if not cliff_passed:
            rejections.append(
                f"Cliff risk ({cr:.2f}) exceeds fragility threshold (0.20)."
            )

        trade_count_passed = trade_count >= 30
        if not trade_count_passed:
            rejections.append(
                f"Trade count ({trade_count}) insufficient for statistical significance (min 30)."
            )

        is_ready = (
            dsr_passed
            and wfe_passed
            and plateau_passed
            and cliff_passed
            and trade_count_passed
        )

        return ProductionGateReport(
            is_production_ready=is_ready,
            dsr_p_value=dsr_val,
            dsr_passed=dsr_passed,
            wfe=wfe,
            wfe_passed=wfe_passed,
            plateau_breadth=pb,
            plateau_passed=plateau_passed,
            cliff_risk=cr,
            cliff_passed=cliff_passed,
            trade_count=trade_count,
            trade_count_passed=trade_count_passed,
            rejection_reasons=rejections,
        )
