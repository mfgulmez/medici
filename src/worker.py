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

from typing import Any

# Global components initialization for worker
_components: dict[str, Any] | None = None
_scheduler_instance: MediciScheduler | None = None


def get_scheduler(ctx: dict[str, Any] | None = None) -> MediciScheduler:
    global _components, _scheduler_instance
    if ctx is not None and "scheduler" in ctx:
        import typing

        return typing.cast(MediciScheduler, ctx["scheduler"])

    if _scheduler_instance is None:
        config = load_config(CONFIG_PATH)
        components = build_app(config)
        _components = components
        _scheduler_instance = MediciScheduler(_components)

    if ctx is not None:
        ctx["components"] = _components
        ctx["scheduler"] = _scheduler_instance

    return _scheduler_instance


async def startup(ctx: dict[str, Any]) -> None:
    logger.info("Worker starting up...")
    get_scheduler(ctx)  # Pre-initialize & store in ctx context


async def shutdown(ctx: dict[str, Any]) -> None:
    logger.info("Worker shutting down...")
    global _components
    components = ctx.get("components") or _components
    if components:
        if "storage" in components and hasattr(components["storage"], "close"):
            try:
                components["storage"].close()
                logger.info("Storage connection closed.")
            except Exception as e:
                logger.warning(f"Error closing storage: {e}")
        if "kap_adapter" in components and hasattr(components["kap_adapter"], "close"):
            try:
                components["kap_adapter"].close()
                logger.info("KAP adapter closed.")
            except Exception as e:
                logger.warning(f"Error closing KAP adapter: {e}")


# Background Task Wrappers
async def fetch_and_cache_prices(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).fetch_and_cache_prices()


async def take_portfolio_snapshot(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).take_portfolio_snapshot()


async def evaluate_signals(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).evaluate_signals()


async def check_kap_disclosures(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).check_kap_disclosures()


async def check_rebalance(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).check_rebalance()


async def send_daily_report(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).send_daily_report()


async def check_data_staleness(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).check_data_staleness()


async def send_weekly_report(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).send_weekly_report()


async def run_shadow_cycle(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).run_shadow_cycle()


async def evaluate_model_degradation(ctx: dict[str, Any]) -> None:
    get_scheduler(ctx).evaluate_model_degradation()


import time


async def worker_health_check(ctx: dict[str, Any]) -> None:
    """Updates worker heartbeat file for readiness probes."""
    try:
        data_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"
        )
        os.makedirs(data_dir, exist_ok=True)
        heartbeat_file = os.path.join(data_dir, ".worker_heartbeat")
        with open(heartbeat_file, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
    except Exception as e:
        logger.warning(f"Failed writing worker heartbeat: {e}")


async def on_job_failure(ctx: dict[str, Any], job_id: str, exc: Exception) -> None:
    """Dispatches system alert notification on worker job failure."""
    logger.error(f"Worker job {job_id} failed with error: {exc}", exc_info=exc)
    try:
        scheduler = get_scheduler(ctx)
        if hasattr(scheduler, "_notification") and scheduler._notification is not None:
            scheduler._notification.send_system_alert(
                f"Worker Job Failure: {job_id}",
                f"Background task {job_id} encountered an unhandled exception:\n\n{exc}",
            )
    except Exception as e:
        logger.error(f"Failed to dispatch job failure notification: {e}")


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
    on_job_failure = on_job_failure
    health_check_key = "arq:health-check"
    on_health_check = worker_health_check
    functions = [
        fetch_and_cache_prices,
        take_portfolio_snapshot,
        evaluate_signals,
        check_kap_disclosures,
        check_rebalance,
        check_data_staleness,
        send_daily_report,
        send_weekly_report,
        run_shadow_cycle,
        evaluate_model_degradation,
    ]

    cron_jobs = [
        # Fetch market data every 15 minutes during weekday market hours (09:00-18:00 TRT)
        cron(
            fetch_and_cache_prices,
            weekday={0, 1, 2, 3, 4},
            hour={9, 10, 11, 12, 13, 14, 15, 16, 17, 18},
            minute={0, 15, 30, 45},
        ),
        # Take portfolio snapshot every hour during market hours (10:00-18:00 TRT)
        cron(
            take_portfolio_snapshot,
            weekday={0, 1, 2, 3, 4},
            hour={10, 11, 12, 13, 14, 15, 16, 17, 18},
            minute=0,
        ),
        # Evaluate signals every 30 minutes during market hours (10:00-18:00 TRT)
        cron(
            evaluate_signals,
            weekday={0, 1, 2, 3, 4},
            hour={10, 11, 12, 13, 14, 15, 16, 17, 18},
            minute={0, 30},
        ),
        # Check KAP disclosures every 5 minutes during market hours (09:30-18:30 TRT)
        cron(
            check_kap_disclosures,
            weekday={0, 1, 2, 3, 4},
            hour={9, 10, 11, 12, 13, 14, 15, 16, 17, 18},
            minute={0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55},
        ),
        # Check rebalance post-market at 18:35 TRT on weekdays
        cron(check_rebalance, weekday={0, 1, 2, 3, 4}, hour=18, minute=35),
        # Shadow cycle post-market at 18:40 TRT on weekdays
        cron(run_shadow_cycle, weekday={0, 1, 2, 3, 4}, hour=18, minute=40),
        # Model degradation evaluation post-market at 18:45 TRT on weekdays
        cron(evaluate_model_degradation, weekday={0, 1, 2, 3, 4}, hour=18, minute=45),
        # Daily report post-market at 19:00 TRT on weekdays
        cron(send_daily_report, weekday={0, 1, 2, 3, 4}, hour=19, minute=0),
        # Weekly report on Sundays at 20:00 TRT
        cron(send_weekly_report, weekday=6, hour=20, minute=0),
    ]
