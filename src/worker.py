import logging
import os
import sys

from arq import cron
from arq.connections import RedisSettings

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import CONFIG_PATH, build_app
from scheduler import MediciScheduler
from src.core.config import load_config

logger = logging.getLogger("arq.worker")

from typing import Any, cast

# Global components initialization for worker
_components: dict[str, Any] | None = None
_scheduler_instance: MediciScheduler | None = None


def get_scheduler() -> MediciScheduler:
    global _components, _scheduler_instance
    if _scheduler_instance is None:
        config = load_config(CONFIG_PATH)
        components = build_app(config)
        _components = components
        _scheduler_instance = MediciScheduler(_components)
    return _scheduler_instance


async def startup(ctx: dict[str, Any]) -> None:
    logger.info("Worker starting up...")
    get_scheduler()  # Pre-initialize


async def shutdown(ctx: dict[str, Any]) -> None:
    logger.info("Worker shutting down...")
    global _components
    if _components and "storage" in _components:
        _components["storage"].close()


# Background Task Wrappers
async def fetch_and_cache_prices(ctx: dict[str, Any]) -> None:
    get_scheduler().fetch_and_cache_prices()


async def take_portfolio_snapshot(ctx: dict[str, Any]) -> None:
    get_scheduler().take_portfolio_snapshot()


async def evaluate_signals(ctx: dict[str, Any]) -> None:
    get_scheduler().evaluate_signals()


async def check_kap_disclosures(ctx: dict[str, Any]) -> None:
    get_scheduler().check_kap_disclosures()


async def check_rebalance(ctx: dict[str, Any]) -> None:
    get_scheduler().check_rebalance()


async def send_daily_report(ctx: dict[str, Any]) -> None:
    get_scheduler().send_daily_report()


async def send_weekly_report(ctx: dict[str, Any]) -> None:
    get_scheduler().send_weekly_report()


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(
        os.getenv("REDIS_URL", "redis://localhost:6379/0")
    )
    max_jobs = 10
    job_timeout = 300
    max_tries = 3
    health_check_interval = 30
    on_startup = startup
    on_shutdown = shutdown
    functions = [
        fetch_and_cache_prices,
        take_portfolio_snapshot,
        evaluate_signals,
        check_kap_disclosures,
        check_rebalance,
        send_daily_report,
        send_weekly_report,
    ]

    cron_jobs = [
        # Fetch market data every 15 minutes during market hours
        cron(fetch_and_cache_prices, minute={0, 15, 30, 45}),
        # Take portfolio snapshot every hour
        cron(take_portfolio_snapshot, minute=0),
        # Evaluate signals every 30 minutes
        cron(evaluate_signals, minute={0, 30}),
        # Check KAP disclosures every 5 minutes (assuming weekday & market hours handled inside the method)
        cron(
            check_kap_disclosures, minute={0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55}
        ),
        # Check rebalance daily at 18:35
        cron(check_rebalance, hour=18, minute=35),
        # Daily report daily at 19:00 (approx, relying on config originally)
        cron(send_daily_report, hour=19, minute=0),
        # Weekly report on Sundays at 20:00 (day 6 in cron is Sunday)
        cron(send_weekly_report, weekday=6, hour=20, minute=0),
    ]
