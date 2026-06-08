from __future__ import annotations

from pathlib import Path

import openpyxl

from t1_automation.tasks.qnh_absence_history_export.processor import (
    check_excel_store,
    clean_numeric_value,
    extract_date_range_from_filename,
)


def test_extract_date_range_from_standard_filename():
    result = extract_date_range_from_filename("门店A_周历史缺勤数据_2026-06-01-2026-06-07.xlsx")

    assert result == ("2026-06-01-2026-06-07", "2026-06-01", "2026-06-07", "周")


def test_clean_numeric_value_handles_currency_and_empty_values():
    assert clean_numeric_value("￥1,234.50") == 1234.5
    assert clean_numeric_value("") is None
    assert clean_numeric_value("not-number") is None


def test_check_excel_store_reads_third_row_i_column(tmp_path: Path):
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.cell(row=3, column=9, value="门店A")
    path = tmp_path / "store.xlsx"
    workbook.save(path)

    assert check_excel_store(path, "门店A") is True
    assert check_excel_store(path, "门店B") is False
