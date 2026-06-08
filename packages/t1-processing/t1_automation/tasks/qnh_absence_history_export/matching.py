from __future__ import annotations

import re
from datetime import datetime

from .models import ExportTask, StatusRecord


def _date_yyyymmdd(value) -> str:
    if hasattr(value, "strftime"):
        return value.strftime("%Y%m%d")
    text = str(value)
    return text.replace("-", "")[:8]


def filter_valid_tasks(tasks: list[ExportTask], records: list[StatusRecord], today: datetime | None = None) -> list[ExportTask]:
    if not records:
        return []
    today_fmt = (today or datetime.now()).strftime("%Y%m%d")
    filtered: list[ExportTask] = []
    for task in tasks:
        if not task.task_name:
            continue
        for record in records:
            start_fmt = _date_yyyymmdd(record.start_date)
            end_fmt = _date_yyyymmdd(record.end_date)
            pattern = re.compile(rf"^导出历史缺勤（新）{today_fmt}_{start_fmt}-{end_fmt}")
            if pattern.match(task.task_name):
                filtered.append(task)
                break
    return filtered


def parse_qnh_task_time(value: str) -> datetime:
    return datetime.strptime(value.replace(".", "-", 2), "%Y-%m-%d %H:%M:%S")


def find_task_in_time_range(record: StatusRecord, tasks: list[ExportTask]) -> ExportTask | None:
    before = record.export_before_time
    after = record.export_after_time
    if isinstance(before, str):
        before = datetime.strptime(before, "%Y-%m-%d %H:%M:%S")
    if isinstance(after, str):
        after = datetime.strptime(after, "%Y-%m-%d %H:%M:%S")

    for task in tasks:
        if not task.op_time:
            continue
        task_time = parse_qnh_task_time(task.op_time)
        if before <= task_time <= after:
            return task
    return None
