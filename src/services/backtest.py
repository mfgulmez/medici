import logging
import os
import typing
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import (
    BENCHMARK_FUNDS,
    BacktestConfig,
    BacktestRequest,
    OptimizationRequest,
    OptimizeRequest,
)
from src.backtest.monte_carlo import MonteCarloValidator
from src.backtest.optimizer import StrategyOptimizer
from src.backtest.plotter import generate_html_report
from src.backtest.result_store import BacktestResultStore, OptimizerResultStore
from src.backtest.simulator import MockStorage
from src.backtest.walk_forward import WalkForwardAnalyzer
from src.core.config import AppConfig
from src.core.exceptions import DataFetchError
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules

logger = logging.getLogger(__name__)


def _sanitize_json_floats(obj: typing.Any) -> typing.Any:
    """Recursively replace NaN, Inf, and -Inf with None for JSON compliance."""
    import math

    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, dict):
        return {k: _sanitize_json_floats(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_sanitize_json_floats(v) for v in obj]
    return obj


class BacktestService:
    def __init__(self, config: AppConfig, market_service: typing.Any):
        self.config = config
        self.market_service = market_service

    def _resolve_risk_free_rate(self, requested_rate: float | None) -> float:
        """Resolve risk_free_rate using 3-tier hierarchy: request > live TCMB API > fallback."""
        if requested_rate is not None:
            return (
                float(requested_rate) / 100.0
                if requested_rate > 1.0
                else float(requested_rate)
            )

        try:
            if self.market_service and hasattr(self.market_service, "get_policy_rate"):
                live_rate = self.market_service.get_policy_rate()
                if live_rate is not None:
                    val = float(live_rate)
                    return val / 100.0 if val > 1.0 else val
        except Exception as e:
            logger.warning(f"Failed to fetch live policy rate for backtest: {e}")

        from src.backtest.models import get_default_risk_free_rate

        return get_default_risk_free_rate()

    def _resolve_cash_yield_rate(
        self, requested_rate: float | None, resolved_rf: float | None = None
    ) -> float:
        """Resolve cash_yield_rate using hierarchy: request > resolved_rf > live TCMB API > fallback."""
        if requested_rate is not None:
            return (
                float(requested_rate) / 100.0
                if requested_rate > 1.0
                else float(requested_rate)
            )

        if resolved_rf is not None:
            return resolved_rf

        try:
            if self.market_service and hasattr(self.market_service, "get_policy_rate"):
                live_rate = self.market_service.get_policy_rate()
                if live_rate is not None:
                    val = float(live_rate)
                    return val / 100.0 if val > 1.0 else val
        except Exception as e:
            logger.warning(f"Failed to fetch live cash yield rate for backtest: {e}")

        from src.backtest.models import get_default_cash_yield_rate

        return get_default_cash_yield_rate()

    def run_backtest(self, req: BacktestRequest) -> dict[str, typing.Any]:
        config = self.config
        market_service = self.market_service
        """Run a backtest and generate HTML report with WFE and Monte Carlo."""
        try:
            start = datetime.strptime(req.start_date, "%Y-%m-%d").date()
            end = datetime.strptime(req.end_date, "%Y-%m-%d").date()

            resolved_rf = self._resolve_risk_free_rate(req.risk_free_rate)
            resolved_cash_yield = self._resolve_cash_yield_rate(
                req.cash_yield_rate, resolved_rf
            )

            # Resolve strategy parameters with hierarchy: req override -> config setting -> system default
            dip_buy = (
                req.dip_buy_atr_multiplier
                if req.dip_buy_atr_multiplier is not None
                else (config.signals.dip_buy_atr_multiplier if config else 2.0)
            )
            profit_take = (
                req.profit_take_atr_multiplier
                if req.profit_take_atr_multiplier is not None
                else (config.signals.profit_take_atr_multiplier if config else 3.0)
            )
            rsi_os = (
                req.rsi_oversold
                if req.rsi_oversold is not None
                else (config.signals.rsi_oversold if config else 25)
            )
            sma_short = (
                int(round(req.sma_short))
                if req.sma_short is not None
                else (config.signals.sma_short if config else 50)
            )
            sma_long = (
                int(round(req.sma_long))
                if req.sma_long is not None
                else (config.signals.sma_long if config else 200)
            )
            profit_take_ratio = (
                float(req.profit_take_ratio)
                if req.profit_take_ratio is not None
                else (config.signals.profit_take_ratio if config else 0.50)
            )
            trailing_stop_atr = (
                float(req.trailing_stop_atr_multiplier)
                if req.trailing_stop_atr_multiplier is not None
                else (
                    getattr(config.signals, "trailing_stop_atr_multiplier", 2.5)
                    if config
                    else 2.5
                )
            )
            cooldown = (
                int(req.cooldown_days)
                if req.cooldown_days is not None
                else (getattr(config.signals, "cooldown_days", 3) if config else 3)
            )
            min_holding_bars = (
                int(req.min_holding_bars)
                if req.min_holding_bars is not None
                else (getattr(config.signals, "min_holding_bars", 2) if config else 2)
            )

            cfg = BacktestConfig(
                start_date=start,
                end_date=end,
                initial_capital=Decimal(str(req.initial_capital)),
                use_kelly=req.use_kelly,
                use_atr=req.use_atr,
                risk_free_rate=resolved_rf,
                benchmark_tickers=list(BENCHMARK_FUNDS.keys()),
                simulate_valor=True,
                simulate_stopaj=True,
                enable_risk_manager=True,
                max_asset_weight=0.15,
                accrue_cash_yield=req.accrue_cash_yield,
                cash_yield_annual_rate=resolved_cash_yield,
                inflation_annual_rate=req.inflation_annual_rate,
                use_dynamic_inflation=req.use_dynamic_inflation,
                rsi_oversold=rsi_os,
                dip_buy_atr_multiplier=dip_buy,
                profit_take_atr_multiplier=profit_take,
                enable_trend_filter=req.enable_trend_filter,
                sma_short=sma_short,
                sma_long=sma_long,
                profit_take_ratio=profit_take_ratio,
                enable_trailing_stop=req.enable_trailing_stop,
                trailing_stop_atr_multiplier=trailing_stop_atr,
                cooldown_days=cooldown,
                min_holding_bars=min_holding_bars,
                source_optimization_id=req.source_optimization_id,
            )

            loader = HistoricalDataLoader(
                tefas=market_service.tefas,
                gold=market_service.gold,
                tcmb=market_service.tcmb,
                bist=market_service.bist,
            )

            all_funds = list(
                set(
                    req.funds_to_trade
                    + [f"TEFAS:{bm}" for bm in BENCHMARK_FUNDS.keys()]
                )
            )
            warmup_start = start - timedelta(days=60)
            loader.load_data(warmup_start, end, all_funds)

            allocator = PortfolioAllocator()

            bt_rules = StrategyRules(
                enable_trend_filter=req.enable_trend_filter,
                sma_short=sma_short,
                sma_long=sma_long,
                profit_take_ratio=profit_take_ratio,
                enable_trailing_stop=req.enable_trailing_stop,
                trailing_stop_atr_multiplier=trailing_stop_atr,
                cooldown_days=cooldown,
                min_holding_bars=min_holding_bars,
                dip_buy_atr_multiplier=dip_buy,
                profit_take_atr_multiplier=profit_take,
                rsi_oversold=rsi_os,
                rsi_overbought=config.signals.rsi_overbought if config else 70,
            )
            bt_signal_engine = SignalEngine(
                rules=bt_rules,
                cooldown_days=bt_rules.cooldown_days,
                storage=MockStorage(),
            )

            engine = BacktestEngine(
                config=cfg,
                data_loader=loader,
                signal_engine=bt_signal_engine,
                allocator=allocator,
                app_config=config,
            )

            try:
                result = engine.run(req.funds_to_trade)
            except DataFetchError as e:
                raise HTTPException(status_code=400, detail=str(e))

            wf_res_dict = None
            if req.run_walk_forward:
                try:
                    wf_analyzer = WalkForwardAnalyzer(
                        engine=engine, preset=req.wf_preset
                    )
                    wf_rep = wf_analyzer.run(req.funds_to_trade)
                    wf_res_dict = {
                        "wfe_ratio": wf_rep.wfe,
                        "is_return_pct": wf_rep.avg_is_return_pct,
                        "oos_return_pct": wf_rep.avg_oos_return_pct,
                        "is_overfitted": wf_rep.wfe < 0.5,
                        "preset_name": req.wf_preset,
                        "windows_count": len(wf_rep.windows),
                    }
                except Exception as e_wf:
                    logger.warning(f"Walk-Forward analysis failed: {e_wf}")

            mc_res_dict = None
            if req.run_monte_carlo:
                try:
                    mc_validator = MonteCarloValidator(n_simulations=req.mc_simulations)
                    mc_rep = mc_validator.validate(original_result=result)
                    mc_res_dict = {
                        "p_value": mc_rep.p_value,
                        "ci_lower_pct": mc_rep.return_ci_lower,
                        "ci_upper_pct": mc_rep.return_ci_upper,
                        "max_dd_95_pct": mc_rep.max_dd_ci_upper,
                        "is_significant": mc_rep.p_value < 0.05,
                        "simulations": req.mc_simulations,
                    }
                except Exception as e_mc:
                    logger.warning(f"Monte Carlo validation failed: {e_mc}")

            # Auto-save backtest result to persistent JSON store (Faz 1 / B7)
            saved_result_id = None
            try:
                store = BacktestResultStore()
                saved_result_id = store.save(result, label=req.label)
            except Exception as e_save:
                logger.warning(
                    f"Failed to auto-save backtest result to store: {e_save}"
                )

            reports_dir = os.path.join(os.getcwd(), "data", "reports")
            os.makedirs(reports_dir, exist_ok=True)
            report_filename = "backtest_report.html"
            report_path = os.path.join(reports_dir, report_filename)
            generate_html_report(result, report_path)

            snapshots = [
                {
                    "date": s.date,
                    "total_value": float(s.total_value),
                    "cash": float(s.cash),
                }
                for s in result.daily_snapshots
            ]

            bm_summary = []
            if result.benchmark_metrics:
                for bm_code, metrics in result.benchmark_metrics.items():
                    desc = BENCHMARK_FUNDS.get(bm_code, bm_code)
                    bm_summary.append(
                        {
                            "code": bm_code,
                            "name": desc,
                            "alpha": metrics.get("alpha", 0.0),
                            "beta": metrics.get("beta", 1.0),
                            "r_squared": metrics.get("r_squared", 0.0),
                            "bm_return_pct": metrics.get("benchmark_return_pct", 0.0),
                        }
                    )

            # Format trade log for API response
            formatted_trades = []
            if result.trade_log:
                for t in result.trade_log[-200:]:  # Limit to latest 200 trades
                    formatted_trades.append(
                        {
                            "trade_date": str(t.trade_date),
                            "settlement_date": str(t.settlement_date)
                            if t.settlement_date
                            else None,
                            "asset_code": t.asset_code,
                            "action": t.action,
                            "reason": getattr(t, "reason", None),
                            "quantity": float(t.quantity),
                            "execution_price": float(t.execution_price),
                            "commission": float(t.commission),
                            "stopaj": float(t.stopaj),
                            "net_proceeds": float(t.net_proceeds),
                            "pnl": float(t.pnl) if t.pnl is not None else None,
                            "pnl_pct": float(t.pnl_pct)
                            if hasattr(t, "pnl_pct") and t.pnl_pct is not None
                            else None,
                        }
                    )

            raw_response = {
                "status": "success",
                "message": "Backtest completed.",
                "result_id": saved_result_id,
                "return_pct": result.total_return_pct,
                # Performance Attribution (Ticket 11 / ADR 0010 / ADR 0011)
                "pure_trading_return_pct": result.pure_trading_return_pct,
                "cash_yield_return_pct": result.cash_yield_return_pct,
                "pure_trading_sharpe": result.pure_trading_sharpe,
                "total_stopaj_paid": float(result.total_stopaj_paid),
                "total_commissions_paid": float(result.total_commissions_paid),
                "tax_drag_pct": result.tax_drag_pct,
                "max_dd_pct": result.max_drawdown_pct,
                "sharpe_ratio": result.sharpe_ratio,
                "sortino_ratio": result.sortino_ratio
                if result.sortino_ratio is not None
                else 0.0,
                "calmar_ratio": result.calmar_ratio
                if result.calmar_ratio is not None
                else 0.0,
                "var_95": result.var_95 if result.var_95 is not None else 0.0,
                "cvar_95": result.cvar_95 if result.cvar_95 is not None else 0.0,
                "alpha": result.alpha if result.alpha is not None else 0.0,
                "beta": result.beta if result.beta is not None else 0.0,
                "win_rate": result.win_rate if result.win_rate is not None else 0.0,
                "profit_factor": result.profit_factor
                if result.profit_factor is not None
                else 0.0,
                "total_trades": result.total_trades_executed,
                "daily_snapshots": snapshots,
                "report_url": f"/api/backtest/report/{report_filename}",
                "benchmark_summary": bm_summary,
                "wf_result": wf_res_dict,
                "mc_result": mc_res_dict,
                # Faz 2 Extended Analytics
                "rolling_sharpe": result.rolling_sharpe,
                "rolling_drawdown": result.rolling_drawdown,
                "rolling_beta": result.rolling_beta,
                "monthly_returns": result.monthly_returns,
                "return_distribution": result.return_distribution,
                "trade_summary": result.trade_summary,
                "trade_log": formatted_trades,
                "cagr": result.cagr,
                "real_total_return_pct": result.real_total_return_pct,
                "real_cagr": result.real_cagr,
            }

            return typing.cast(
                dict[str, typing.Any], _sanitize_json_floats(raw_response)
            )

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Backtest Failed: {e}")
            raise HTTPException(status_code=500, detail=f"Backtest failed: {str(e)}")

    def run_optimization(self, req: OptimizeRequest) -> dict[str, typing.Any]:
        config = self.config
        market_service = self.market_service
        """Run strategy parameter optimization and validate top candidates."""
        try:
            start = datetime.strptime(req.start_date, "%Y-%m-%d").date()
            end = datetime.strptime(req.end_date, "%Y-%m-%d").date()

            resolved_rf = self._resolve_risk_free_rate(req.risk_free_rate)
            resolved_cash_yield = self._resolve_cash_yield_rate(
                req.cash_yield_rate, resolved_rf
            )

            cfg = BacktestConfig(
                start_date=start,
                end_date=end,
                initial_capital=Decimal(str(req.initial_capital)),
                risk_free_rate=resolved_rf,
                benchmark_tickers=[],
                simulate_valor=True,
                simulate_stopaj=True,
                enable_risk_manager=True,
                max_asset_weight=0.15,
                accrue_cash_yield=req.accrue_cash_yield,
                cash_yield_annual_rate=resolved_cash_yield,
                inflation_annual_rate=req.inflation_annual_rate,
                use_dynamic_inflation=req.use_dynamic_inflation,
            )

            loader = HistoricalDataLoader(
                tefas=market_service.tefas,
                gold=market_service.gold,
                tcmb=market_service.tcmb,
                bist=market_service.bist,
            )

            warmup_start = start - timedelta(days=60)
            loader.load_data(warmup_start, end, req.funds_to_trade)

            allocator = PortfolioAllocator()

            bt_rules = StrategyRules(
                dip_buy_atr_multiplier=config.signals.dip_buy_atr_multiplier
                if config
                else 2.0,
                profit_take_atr_multiplier=config.signals.profit_take_atr_multiplier
                if config
                else 3.0,
                rsi_oversold=config.signals.rsi_oversold if config else 30,
                rsi_overbought=config.signals.rsi_overbought if config else 70,
            )
            bt_signal_engine = SignalEngine(
                rules=bt_rules,
                cooldown_days=bt_rules.cooldown_days,
                storage=MockStorage(),
            )

            engine = BacktestEngine(
                config=cfg,
                data_loader=loader,
                signal_engine=bt_signal_engine,
                allocator=allocator,
                app_config=config,
            )

            optimizer = StrategyOptimizer(engine, config=config)

            param_grid = {
                "rsi_oversold": typing.cast(list[typing.Any], req.rsi_oversold_range),
                "dip_buy_atr_multiplier": typing.cast(
                    list[typing.Any], req.dip_buy_atr_range
                ),
                "profit_take_atr_multiplier": typing.cast(
                    list[typing.Any], req.profit_take_atr_range
                ),
                "sma_short": typing.cast(list[typing.Any], req.sma_short_range),
                "sma_long": typing.cast(list[typing.Any], req.sma_long_range),
                "profit_take_ratio": typing.cast(
                    list[typing.Any], req.profit_take_ratio_range
                ),
                "cooldown_days": typing.cast(list[typing.Any], req.cooldown_days_range),
                "trailing_stop_atr_multiplier": typing.cast(
                    list[typing.Any], req.trailing_stop_atr_range
                ),
            }

            if (
                getattr(req, "optimization_type", "strategy_params")
                == "portfolio_weights"
            ):
                res = optimizer.optimize_portfolio_weights(
                    OptimizationRequest(
                        funds_to_trade=req.funds_to_trade,
                        start_date=start,
                        end_date=end,
                        initial_capital=req.initial_capital,
                        optimization_type="portfolio_weights",
                        method=req.method,
                        objective=req.objective,
                        max_evals=req.max_evals,
                        max_asset_weight=getattr(req, "max_asset_weight", 0.25),
                    )
                )
            else:
                res = optimizer.optimize(
                    funds=req.funds_to_trade,
                    param_grid=param_grid,
                    method=req.method,
                    objective=req.objective,
                    max_evals=req.max_evals,
                    top_n=req.top_n,
                )

            # Auto-save optimization study to persistent JSON store
            saved_study_id = None
            try:
                opt_store = OptimizerResultStore()
                saved_study_id = opt_store.save(
                    res,
                    req_params={
                        "funds_to_trade": req.funds_to_trade,
                        "start_date": req.start_date,
                        "end_date": req.end_date,
                        "method": req.method,
                        "objective": req.objective,
                    },
                    label=req.label,
                )
            except Exception as e_save:
                logger.warning(
                    f"Failed to auto-save optimization study to store: {e_save}"
                )

            return {
                "status": "success",
                "id": saved_study_id,
                "message": f"Optimizasyon {res.total_combinations_tested} kombinasyon üzerinde tamamlandı.",
                "best_params": res.best_params,
                "best_score": res.best_score,
                "objective": res.objective,
                "method": res.method,
                "total_combinations_tested": res.total_combinations_tested,
                "execution_time_seconds": round(res.execution_time_seconds, 2),
                "top_candidates": res.top_candidates,
                "p_value": res.p_value,
                "is_statistically_significant": res.is_statistically_significant,
                "stability_score": res.stability_score,
                "optimal_weights": res.optimal_weights,
            }

        except Exception as e:
            logger.error(f"Optimize Failed: {e}")
            raise HTTPException(
                status_code=500, detail=f"Optimizasyon başarısız: {str(e)}"
            )

    @classmethod
    async def evaluate_production_gate(cls, study_id: str) -> typing.Any:
        from src.backtest.metrics import PerformanceMetrics
        from src.backtest.result_store import OptimizerResultStore

        opt_store = OptimizerResultStore()
        study_data = opt_store.load(study_id)
        if not study_data:
            raise HTTPException(
                status_code=404,
                detail=f"Optimization study '{study_id}' not found.",
            )

        dsr_p_val = study_data.get("dsr_p_value")
        pb = study_data.get("plateau_breadth")
        cr = study_data.get("cliff_risk")
        wf = study_data.get("walk_forward_result")
        wfe = None
        if wf and isinstance(wf, dict):
            in_s = wf.get("in_sample_sharpe")
            out_s = wf.get("out_of_sample_sharpe")
            if in_s is not None and in_s > 0 and out_s is not None:
                wfe = round(float(out_s / in_s), 2)

        all_res = study_data.get("all_results", [])
        trades_count = 0
        if all_res:
            best_res = all_res[0]
            trades_count = int(
                best_res.get("trades_count", best_res.get("total_trades", 0))
            )

        return PerformanceMetrics.evaluate_production_gate(
            dsr_p_value=dsr_p_val,
            wfe=wfe,
            plateau_breadth=pb,
            cliff_risk=cr,
            trade_count=trades_count,
        )
