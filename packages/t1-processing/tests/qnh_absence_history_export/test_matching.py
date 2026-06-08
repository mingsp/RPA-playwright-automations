from __future__ import annotations

from datetime import date, datetime

from t1_automation.tasks.qnh_absence_history_export.matching import filter_valid_tasks, find_task_in_time_range
from t1_automation.tasks.qnh_absence_history_export.models import ExportTask, StatusRecord


def make_record() -> StatusRecord:
    return StatusRecord(
        data_source_name="缺勤商品-新",
        store="门店A",
        start_date=date(2026, 6, 1),
        end_date=date(2026, 6, 7),
        data_storage_status=None,
        create_time=datetime(2026, 6, 8, 10, 1, 0),
        export_before_time=datetime(2026, 6, 8, 10, 0, 0),
        export_after_time=datetime(2026, 6, 8, 10, 0, 10),
        remark="周",
    )


def test_filter_valid_tasks_matches_today_and_range():
    tasks = [
        ExportTask("导出历史缺勤（新）20260608_20260601-20260607_abc", "已完成", "2026.06.08 10:00:05", "/api/file"),
        ExportTask("导出历史缺勤（新）20260608_20260501-20260531_abc", "已完成", "2026.06.08 10:00:05", "/api/file"),
    ]

    result = filter_valid_tasks(tasks, [make_record()], today=datetime(2026, 6, 8))

    assert len(result) == 1
    assert result[0].task_name.endswith("20260601-20260607_abc")


def test_find_task_in_time_range_uses_export_window():
    record = make_record()
    tasks = [
        ExportTask("old", "已完成", "2026.06.08 09:59:59", "old"),
        ExportTask("target", "已完成", "2026.06.08 10:00:05", "target"),
    ]

    result = find_task_in_time_range(record, tasks)

    assert result is not None
    assert result.download_url == "target"
