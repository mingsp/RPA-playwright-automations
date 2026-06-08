from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta


@dataclass(frozen=True)
class ExportDateRange:
    start_ymd: str
    end_ymd: str
    remark: str


def get_export_date_range(today: date | None = None) -> ExportDateRange:
    current = today or date.today()

    if current.day == 1:
        first_day_current_month = current.replace(day=1)
        last_day_last_month = first_day_current_month - timedelta(days=1)
        first_day_last_month = last_day_last_month.replace(day=1)
        return ExportDateRange(
            start_ymd=first_day_last_month.strftime("%Y%m%d"),
            end_ymd=last_day_last_month.strftime("%Y%m%d"),
            remark="月",
        )

    return ExportDateRange(
        start_ymd=(current - timedelta(days=7)).strftime("%Y%m%d"),
        end_ymd=(current - timedelta(days=1)).strftime("%Y%m%d"),
        remark="周",
    )


def ymd_to_dash(value: str) -> str:
    return f"{value[0:4]}-{value[4:6]}-{value[6:8]}"
