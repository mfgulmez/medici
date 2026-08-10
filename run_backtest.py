import logging
from datetime import date, timedelta
from decimal import Decimal

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BENCHMARK_FUNDS, BacktestConfig
from src.backtest.plotter import generate_html_report
from src.core.config import load_config
from src.market.adapters.gold_adapter import GoldAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.tefas_adapter import TEFASAdapter
from src.market.isbank_fetcher import ISBankFetcher
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("BacktestRunner")


class DummyStorage:
    def save_signal(self, sig):
        pass

    def get_signals(self, active_only):
        return []


def main():
    logger.info("Initializing Backtest Components...")
    config = load_config("config/settings.json")

    tefas = TEFASAdapter()
    tcmb = TCMBAdapter()
    gold = GoldAdapter(tcmb)
    isbank = ISBankFetcher()

    rules = StrategyRules(
        dip_buy_atr_multiplier=config.signals.dip_buy_atr_multiplier,
        profit_take_atr_multiplier=config.signals.profit_take_atr_multiplier,
        profit_take_ratio=config.signals.profit_take_ratio,
        rsi_oversold=config.signals.rsi_oversold,
        rsi_overbought=config.signals.rsi_overbought,
    )
    signal_engine = SignalEngine(
        rules=rules.get_rules(),
        cooldown_days=rules.cooldown_days,
        storage=DummyStorage(),
    )
    allocator = PortfolioAllocator()

    loader = HistoricalDataLoader(tefas, gold, tcmb, isbank_fetcher=isbank)

    # 3-month backtest with configurable risk-free rate
    end = date.today()
    start = end - timedelta(days=90)
    funds = ["TEFAS:TIE", "TEFAS:TI3"]

    # Include benchmark funds in data loading
    all_funds = funds.copy()
    for bm in BENCHMARK_FUNDS.keys():
        bm_key = f"TEFAS:{bm}"
        if bm_key not in all_funds:
            all_funds.append(bm_key)

    bt_cfg = BacktestConfig(
        start_date=start,
        end_date=end,
        initial_capital=Decimal("50000.0"),
        initial_holdings={"TIE": Decimal("500"), "TI3": Decimal("500")},
        use_kelly=True,
        use_atr=True,
        # New fields
        risk_free_rate=0.425,  # 42.5% TCMB policy rate
        benchmark_tickers=list(BENCHMARK_FUNDS.keys()),
        simulate_valor=True,
        simulate_stopaj=True,
        enable_risk_manager=True,
        max_asset_weight=0.15,
    )

    logger.info("Fetching Historical Data (This might take a minute)...")
    loader.load_data(start, end, all_funds)

    engine = BacktestEngine(
        config=bt_cfg,
        data_loader=loader,
        signal_engine=signal_engine,
        allocator=allocator,
        app_config=config,
    )

    logger.info("Running Engine...")
    result = engine.run(funds)

    logger.info("=" * 60)
    logger.info("BACKTEST RESULTS")
    logger.info(f"  Return: {result.total_return_pct:.2f}%")
    logger.info(f"  Max DD: {result.max_drawdown_pct:.2f}%")
    logger.info(f"  Sharpe: {result.sharpe_ratio:.2f}")
    if result.sortino_ratio is not None:
        logger.info(f"  Sortino: {result.sortino_ratio:.2f}")
    if result.calmar_ratio is not None:
        logger.info(f"  Calmar: {result.calmar_ratio:.2f}")
    if result.alpha is not None:
        logger.info(f"  Alpha (vs TIE): {result.alpha:.4f}")
    if result.beta is not None:
        logger.info(f"  Beta (vs TIE): {result.beta:.4f}")
    if result.var_95 is not None:
        logger.info(f"  VaR 95%: {result.var_95:.4f}")
    if result.cvar_95 is not None:
        logger.info(f"  CVaR 95%: {result.cvar_95:.4f}")
    if result.win_rate is not None:
        logger.info(f"  Win Rate: {result.win_rate:.1%}")
    if result.profit_factor is not None:
        logger.info(f"  Profit Factor: {result.profit_factor:.2f}")
    logger.info(f"  Trades Executed: {result.total_trades_executed}")

    # Benchmark comparison summary
    if result.benchmark_metrics:
        logger.info("-" * 40)
        logger.info("BENCHMARK COMPARISON")
        for bm, metrics in result.benchmark_metrics.items():
            desc = BENCHMARK_FUNDS.get(bm, bm)
            logger.info(
                f"  vs {bm} ({desc}): "
                f"α={metrics['alpha']:.4f}, β={metrics['beta']:.2f}, "
                f"BM Return={metrics['benchmark_return_pct']:.1f}%"
            )

    logger.info("=" * 60)

    report_file = "backtest_report.html"
    generate_html_report(result, report_file)
    logger.info(f"Report saved to {report_file}. Open it in your browser!")


if __name__ == "__main__":
    main()
