from __future__ import annotations

from datetime import date

from t1_automation.tasks.qnh_absence_history_export.dates import get_export_date_range


def test_non_first_day_exports_t_minus_7_to_t_minus_1():
    result = get_export_date_range(date(2026, 6, 8))

    assert result.start_ymd == "20260601"
    assert result.end_ymd == "20260607"
    assert result.remark == "周"


def test_first_day_exports_previous_full_month():
    result = get_export_date_range(date(2026, 6, 1))

    assert result.start_ymd == "20260501"
    assert result.end_ymd == "20260531"
    assert result.remark == "月"
