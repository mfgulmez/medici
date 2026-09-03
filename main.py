"""
Medici — Composition Root

This is the single place in the application where all concrete adapters
are instantiated and wired together. Every other module depends only on
Protocol interfaces (ports), never on concrete implementations.
"""

import logging
import os
import sys
import typing
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.config import AppConfig, load_config
from src.core.logging_config import configure_logging
from src.core.models import AssetType
from src.dashboard.api import router as api_router
from src.dashboard.server import create_app
from src.market.adapters.gold_adapter import GoldAdapter
from src.market.adapters.ipo_adapter import IPOAdapter
from src.market.adapters.kap_adapter import KAPAdapter
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.market.adapters.tefas_adapter import TEFASAdapter
from src.market.cache import MarketCache
from src.market.service import MarketDataService
from src.notifications.adapters.email_adapter import EmailAdapter
from src.notifications.service import NotificationService
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.repository import Repository
from src.persistence.strategy_repository import StrategyProfileRepository
from src.portfolio.rebalancer import Rebalancer
from src.portfolio.tracker import PortfolioTracker
from src.portfolio.valuator import PortfolioValuator
from src.services.strategies import StrategyProfileService
from src.signals.engine import SignalEngine
from src.signals.kap_analyzer import KAPAnalyzer
from src.signals.profile_provider import DatabaseStrategyProfileProvider
from src.signals.rules import StrategyRules

configure_logging()
logger = logging.getLogger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "settings.json")


def _audit_env_file() -> None:
    """Audit .env file permissions."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        try:
            mode = os.stat(env_path).st_mode
            if mode & 0o077:
                logger.warning(
                    "Insecure .env permissions detected. Consider restricting access."
                )
        except Exception as e:
            logger.error(f"Error checking .env file permissions: {e}")


def build_app(config: AppConfig) -> dict[str, Any]:
    """Wire all dependencies and return the running application components."""
    _audit_env_file()

    # --- Infrastructure Layer ---
    storage = SQLiteAdapter(config.db_path)
    repository = Repository(storage)
    cache = MarketCache(default_ttl=config.market.cache_ttl_market)

    # --- Market Data Layer ---
    tefas = TEFASAdapter()
    tcmb = TCMBAdapter()
    gold = GoldAdapter(tcmb_adapter=tcmb)
    ipo = IPOAdapter()
    tracked_funds = [
        t.asset_code
        for t in config.portfolio.targets
        if t.asset_type in (AssetType.MONEY_MARKET, AssetType.EQUITY, AssetType.IPO)
    ]
    market_service = MarketDataService(
        tefas=tefas,
        tcmb=tcmb,
        gold=gold,
        cache=cache,
        ipo=ipo,
        tracked_funds=tracked_funds,
    )

    # --- Portfolio Layer ---
    tracker = PortfolioTracker(storage=storage)
    valuator = PortfolioValuator(
        tracker=tracker,
        market_data=typing.cast(typing.Any, market_service),
        storage=storage,
    )
    rebalancer = Rebalancer(config=config.portfolio)

    # --- Strategy Profiles & Hydration Layer ---
    strategy_profile_repo = StrategyProfileRepository(
        storage.adapter if hasattr(storage, "adapter") else storage
    )
    profile_provider = DatabaseStrategyProfileProvider(
        repository=strategy_profile_repo,
        cache_ttl_seconds=60.0,
    )
    strategy_profile_service = StrategyProfileService(
        repository=strategy_profile_repo,
        profile_provider=profile_provider,
    )

    # --- Signals Layer ---
    rules = StrategyRules(
        dip_buy_atr_multiplier=config.signals.dip_buy_atr_multiplier,
        profit_take_atr_multiplier=config.signals.profit_take_atr_multiplier,
        profit_take_ratio=config.signals.profit_take_ratio,
        rsi_oversold=config.signals.rsi_oversold,
        rsi_overbought=config.signals.rsi_overbought,
    )
    signal_engine = SignalEngine(
        rules=rules,
        cooldown_days=rules.cooldown_days,
        storage=storage,
        profile_provider=profile_provider,
    )

    # --- Notification Layer ---
    email_adapter = EmailAdapter(
        smtp_host=config.notifications.smtp_host,
        smtp_port=config.notifications.smtp_port,
        username=config.notifications.email_from,
        password=config.notifications.smtp_password,
        from_addr=config.notifications.email_from,
        to_addr=config.notifications.email_to,
    )
    notification_service = NotificationService(notifier=email_adapter)

    # --- KAP Layer ---
    kap_adapter = KAPAdapter()
    kap_analyzer = KAPAnalyzer(
        api_key=config.kap.gemini_api_key, model=config.kap.gemini_model
    )

    # --- Dashboard Layer ---
    import asyncio

    shutdown_event = asyncio.Event()

    async def start_background_scheduler() -> None:
        from datetime import datetime

        async def _scheduler_loop() -> None:
            sched_logger = logging.getLogger("scheduler")
            while not shutdown_event.is_set():
                now = datetime.now()
                try:
                    # TCMB: 15:35 on weekdays
                    if now.hour == 15 and now.minute == 35 and now.weekday() < 5:
                        sched_logger.info("Scheduled TCMB refresh (15:35)")
                        market_service.tcmb._xml_cache = None
                        market_service.cache.invalidate("tcmb_all_rates")
                        rates = market_service.tcmb.get_all_exchange_rates()
                        market_service.cache.set("tcmb_all_rates", rates, ttl=86400)
                        for code, rate in rates.items():
                            market_service.cache.set(f"fx_{code}", rate, ttl=86400)

                    # Gold: hourly at minute 0
                    if now.minute == 0:
                        sched_logger.info("Scheduled gold refresh (hourly)")
                        market_service.cache.invalidate("gold_price")
                        price = market_service.gold.get_gold_price()
                        market_service.cache.set("gold_price", price, ttl=7200)

                    # IPO: every 6 hours (00:05, 06:05, 12:05, 18:05)
                    if now.hour % 6 == 0 and now.minute == 5:
                        sched_logger.info("Scheduled IPO refresh (6-hourly)")
                        market_service.cache.invalidate("active_ipos")
                        market_service.get_active_ipos()

                    # Portfolio Snapshot: hourly at minute 15 (to avoid clash with gold/IPO at 00/05)
                    if now.minute == 15:
                        sched_logger.info(
                            "Taking scheduled portfolio snapshot (hourly)"
                        )
                        try:
                            snapshot = valuator.get_portfolio_snapshot()
                            storage.save_portfolio_snapshot(snapshot)
                            sched_logger.info(
                                f"Saved snapshot: {snapshot.total_value} TL"
                            )
                        except Exception as e:
                            sched_logger.error(f"Snapshot error: {e}")

                except Exception as e:
                    sched_logger.error(f"Scheduled refresh error: {e}")

                try:
                    await asyncio.wait_for(shutdown_event.wait(), timeout=60)
                except TimeoutError:
                    pass

        asyncio.create_task(_scheduler_loop())

    @asynccontextmanager
    async def app_lifespan(app: FastAPI) -> AsyncIterator[None]:
        await start_background_scheduler()
        yield
        logger.info("Gracefully shutting down background scheduler...")
        shutdown_event.set()

    app = create_app(
        api_router,
        market_service=market_service,
    )
    app.router.lifespan_context = app_lifespan
    app.state.shutdown_event = shutdown_event

    app.state.portfolio_valuator = valuator
    app.state.signal_engine = signal_engine
    app.state.storage = storage
    app.state.market_service = market_service
    app.state.portfolio_tracker = tracker
    app.state.rebalancer = rebalancer
    app.state.config = config
    app.state.kap_adapter = kap_adapter
    app.state.kap_analyzer = kap_analyzer
    app.state.notification_service = notification_service
    app.state.profile_provider = profile_provider
    app.state.strategy_profile_repo = strategy_profile_repo
    app.state.strategy_profile_service = strategy_profile_service

    return {
        "app": app,
        "storage": storage,
        "repository": repository,
        "market_service": market_service,
        "tracker": tracker,
        "valuator": valuator,
        "rebalancer": rebalancer,
        "signal_engine": signal_engine,
        "notification_service": notification_service,
        "kap_adapter": kap_adapter,
        "kap_analyzer": kap_analyzer,
        "config": config,
        "profile_provider": profile_provider,
        "strategy_profile_repo": strategy_profile_repo,
        "strategy_profile_service": strategy_profile_service,
    }


# --- Global App Instance for ASGI Servers ---
# Only eagerly initialize when loaded as the ASGI entry module (e.g. by
# uvicorn "main:app") or run directly.  The arq worker imports build_app
# and CONFIG_PATH but initialises lazily in get_scheduler(), so we must
# not open the DB here when the worker is the entry point.
app: FastAPI | None = None
config: AppConfig | None = None


def _init_app() -> None:
    global app, config
    if app is not None:
        return
    try:
        config = load_config(CONFIG_PATH)
        components = build_app(config)
        app = components["app"]
    except Exception as e:
        logger.error(f"Failed to initialize global app: {e}")
        raise


# Eagerly init unless we are being imported by the arq worker
if not os.environ.get("ARQ_WORKER"):
    _init_app()


def main() -> None:
    """Entry point: run dashboard server."""
    _init_app()
    assert config is not None
    logger.info("Starting Medici...")
    logger.info(f"Dashboard: http://{config.dashboard_host}:{config.dashboard_port}")
    logger.info("Press Ctrl+C to stop.")

    # Suppress watchfiles OS-level change detection spam
    logging.getLogger("watchfiles.main").setLevel(logging.WARNING)

    import uvicorn

    # Use the import string "main:app" to enable reload
    uvicorn.run(
        "main:app",
        host=config.dashboard_host,
        port=config.dashboard_port,
        log_level="info",
        reload=True,
    )


if __name__ == "__main__":
    main()
