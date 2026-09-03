import logging
from datetime import date, datetime

from src.market.adapters.evds_adapter import EVDSAdapter
from src.persistence.cpi_repository import CPIHistoryRepository

logger = logging.getLogger(__name__)


def sync_cpi_data(
    evds_adapter: EVDSAdapter | None = None,
    cpi_repo: CPIHistoryRepository | None = None,
    force_full: bool = False,
) -> int:
    """Synchronize CPI (TÜFE) data from TCMB EVDS into local persistence.

    If database is empty or force_full=True, fetches from 2010 to current date.
    Otherwise fetches from the last known year_month to current date.
    """
    adapter = evds_adapter or EVDSAdapter()
    repo = cpi_repo or CPIHistoryRepository()

    if not adapter.api_key:
        logger.warning(
            "[CPISync] EVDS_API_KEY is not configured. Skipping CPI synchronization."
        )
        return 0

    existing_count = repo.count()
    start_date = date(2010, 1, 1)

    if existing_count > 0 and not force_full:
        # Check from 1 year prior to ensure latest revisions are captured
        today = datetime.now().date()
        start_date = date(today.year - 1, 1, 1)

    logger.info(f"[CPISync] Fetching CPI data from EVDS starting from {start_date}...")
    records = adapter.fetch_cpi_history(start_date=start_date)

    if not records:
        logger.warning("[CPISync] No CPI records retrieved from EVDS.")
        return 0

    saved_count: int = int(repo.upsert_batch(records))
    logger.info(
        f"[CPISync] Successfully synchronized {saved_count} CPI records into database."
    )
    return saved_count
