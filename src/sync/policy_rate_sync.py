import logging
from datetime import date, datetime

from src.market.adapters.evds_adapter import EVDSAdapter
from src.persistence.policy_rate_repository import PolicyRateRepository

logger = logging.getLogger(__name__)


def sync_policy_rate_data(
    evds_adapter: EVDSAdapter | None = None,
    repo: PolicyRateRepository | None = None,
    force_full: bool = False,
) -> int:
    """Synchronize TCMB policy rate / repo rate data from EVDS into local persistence.

    If database is empty or force_full=True, fetches from 2018 to current date.
    Otherwise fetches from 1 year prior to current date to capture recent adjustments.
    """
    adapter = evds_adapter or EVDSAdapter()
    rate_repo = repo or PolicyRateRepository()

    if not adapter.api_key:
        logger.warning(
            "[PolicyRateSync] EVDS_API_KEY is not configured. Skipping policy rate synchronization."
        )
        return 0

    existing_count = rate_repo.count()
    start_date = date(2018, 1, 1)

    if existing_count > 0 and not force_full:
        today = datetime.now().date()
        start_date = date(today.year - 1, 1, 1)

    logger.info(
        f"[PolicyRateSync] Fetching policy rate data from EVDS starting from {start_date}..."
    )
    records = adapter.fetch_policy_rate_history(start_date=start_date)

    if not records:
        logger.warning("[PolicyRateSync] No policy rate records retrieved from EVDS.")
        return 0

    saved_count: int = int(rate_repo.upsert_batch(records))
    logger.info(
        f"[PolicyRateSync] Successfully synchronized {saved_count} policy rate records into database."
    )
    return saved_count
