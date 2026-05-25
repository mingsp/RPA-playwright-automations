from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


SHANGHAI_TZ = ZoneInfo("Asia/Shanghai")


def today_shanghai() -> date:
    return datetime.now(SHANGHAI_TZ).date()


def last_complete_week(anchor: date | None = None) -> tuple[date, date]:
    """Return the previous Monday-Sunday window for the anchor date."""
    current = anchor or today_shanghai()
    this_week_monday = current - timedelta(days=current.weekday())
    start = this_week_monday - timedelta(days=7)
    return start, start + timedelta(days=6)


def parse_week_start(value: str) -> date:
    start = date.fromisoformat(value)
    if start.weekday() != 0:
        raise ValueError(f"week-start must be a Monday, got {value}")
    return start


def week_end(start: date) -> date:
    return start + timedelta(days=6)


def week_label(start: date, end: date) -> str:
    return f"{start.isoformat()}_{end.isoformat()}"


def compact_date(value: date) -> str:
    return value.strftime("%Y%m%d")

