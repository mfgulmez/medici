from datetime import date, datetime, timedelta
from typing import Union

# Official Turkish Financial Market Holidays (2023 - 2027)
TR_HOLIDAYS: set[str] = {
    # 2023
    "2023-01-01",
    "2023-04-21",
    "2023-04-22",
    "2023-04-23",
    "2023-05-01",
    "2023-05-19",
    "2023-06-28",
    "2023-06-29",
    "2023-06-30",
    "2023-07-01",
    "2023-07-15",
    "2023-08-30",
    "2023-10-29",
    # 2024
    "2024-01-01",
    "2024-04-10",
    "2024-04-11",
    "2024-04-12",
    "2024-04-23",
    "2024-05-01",
    "2024-05-19",
    "2024-06-16",
    "2024-06-17",
    "2024-06-18",
    "2024-06-19",
    "2024-07-15",
    "2024-08-30",
    "2024-10-29",
    # 2025
    "2025-01-01",
    "2025-03-30",
    "2025-03-31",
    "2025-04-01",
    "2025-04-23",
    "2025-05-01",
    "2025-05-19",
    "2025-06-06",
    "2025-06-07",
    "2025-06-08",
    "2025-06-09",
    "2025-07-15",
    "2025-08-30",
    "2025-10-29",
    # 2026
    "2026-01-01",
    "2026-03-20",
    "2026-03-21",
    "2026-03-22",
    "2026-04-23",
    "2026-05-01",
    "2026-05-19",
    "2026-05-27",
    "2026-05-28",
    "2026-05-29",
    "2026-05-30",
    "2026-07-15",
    "2026-08-30",
    "2026-10-29",
    # 2027
    "2027-01-01",
    "2027-03-09",
    "2027-03-10",
    "2027-03-11",
    "2027-04-23",
    "2027-05-01",
    "2027-05-17",
    "2027-05-18",
    "2027-05-19",
    "2027-05-20",
    "2027-07-15",
    "2027-08-30",
    "2027-10-29",
}


def is_business_day(d: Union[date, datetime]) -> bool:
    """Check if a date is a Turkish financial business day (Mon-Fri, non-holiday)."""
    target = d.date() if isinstance(d, datetime) else d
    if target.weekday() >= 5:
        return False
    return target.strftime("%Y-%m-%d") not in TR_HOLIDAYS


def add_business_days(
    start_dt: Union[date, datetime], num_days: int
) -> Union[date, datetime]:
    """Add N business days to a date, skipping weekends and official Turkish holidays."""
    is_datetime = isinstance(start_dt, datetime)
    current = start_dt.date() if is_datetime else start_dt
    added = 0

    while added < num_days:
        current += timedelta(days=1)
        if current.weekday() < 5 and current.strftime("%Y-%m-%d") not in TR_HOLIDAYS:
            added += 1

    if is_datetime:
        assert isinstance(start_dt, datetime)
        return datetime.combine(current, start_dt.time(), tzinfo=start_dt.tzinfo)
    return current
