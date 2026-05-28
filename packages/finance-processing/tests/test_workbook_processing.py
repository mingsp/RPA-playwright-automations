from pathlib import Path
import zipfile
from datetime import date

from openpyxl import Workbook, load_workbook

from finance_automation.workbooks import (
    JD_BILL_DATE_COLUMNS,
    TAOBAO_REQUIRED_SHEETS,
    extract_single_excel_from_zip,
    keep_only_sheets,
    validate_min_sheet_rows,
    validate_required_date_columns,
)


def make_workbook(path: Path, sheet_names: list[str]) -> None:
    workbook = Workbook()
    workbook.active.title = sheet_names[0]
    for name in sheet_names[1:]:
        workbook.create_sheet(name)
    workbook.save(path)


def test_keep_only_sheets_removes_unneeded_taobao_sheets(tmp_path):
    source = tmp_path / "taobao_raw.xlsx"
    output = tmp_path / "taobao_clean.xlsx"
    sheet_names = [
        "无关sheet1",
        "全部账单汇总",
        "销售账单汇总",
        "销售账单明细",
        "激励账单",
        "账单字段说明",
        "无关sheet2",
    ]
    make_workbook(source, sheet_names)

    keep_only_sheets(source, output, TAOBAO_REQUIRED_SHEETS)

    workbook = load_workbook(output, read_only=True)
    try:
        assert workbook.sheetnames == list(TAOBAO_REQUIRED_SHEETS)
    finally:
        workbook.close()


def test_keep_only_sheets_fails_when_required_sheet_is_missing(tmp_path):
    source = tmp_path / "taobao_raw.xlsx"
    output = tmp_path / "taobao_clean.xlsx"
    make_workbook(source, ["全部账单汇总", "销售账单汇总"])

    try:
        keep_only_sheets(source, output, TAOBAO_REQUIRED_SHEETS)
    except ValueError as exc:
        assert "Missing required sheets" in str(exc)
        assert "销售账单明细" in str(exc)
    else:
        raise AssertionError("Expected missing required sheet to fail")


def test_extract_single_excel_from_zip_returns_the_only_workbook(tmp_path):
    source_excel = tmp_path / "账单明细.xlsx"
    make_workbook(source_excel, ["Sheet1"])
    zip_path = tmp_path / "jd.zip"
    output_dir = tmp_path / "extracted"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(source_excel, arcname="inner/账单明细.xlsx")

    extracted = extract_single_excel_from_zip(zip_path, output_dir)

    assert extracted.name == "账单明细.xlsx"
    assert extracted.exists()
    workbook = load_workbook(extracted, read_only=True)
    try:
        assert workbook.sheetnames == ["Sheet1"]
    finally:
        workbook.close()


def test_validate_required_date_columns_uses_bill_date_only(tmp_path):
    source = tmp_path / "taobao.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "销售账单明细"
    sheet.append(["门店ID", "门店名称", "城市", "账单日期", "入账日期", "订单序号", "订单号", "订单创建时间", "订单完成时间"])
    sheet.append(["1", "店铺", "城市", "2026-05-24", "2026-05-27", "1", "order-1", "2026-05-24 23:56:06", "2026-05-25 00:13:39"])
    workbook.save(source)

    summary = validate_required_date_columns(
        source,
        {"销售账单明细": "D"},
        date(2026, 5, 18),
        date(2026, 5, 24),
    )

    assert summary["销售账单明细"]["min"] == "2026-05-24"
    assert summary["销售账单明细"]["max"] == "2026-05-24"


def test_validate_required_date_columns_rejects_out_of_range_bill_date(tmp_path):
    source = tmp_path / "taobao.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "销售账单汇总"
    sheet.append(["账单日期", "入账日期"])
    sheet.append(["2026-05-25", "2026-05-28"])
    workbook.save(source)

    try:
        validate_required_date_columns(
            source,
            {"销售账单汇总": "A"},
            date(2026, 5, 18),
            date(2026, 5, 24),
        )
    except ValueError as exc:
        assert "outside expected range" in str(exc)
        assert "2026-05-25" in str(exc)
    else:
        raise AssertionError("Expected out-of-range bill date to fail")


def test_validate_required_date_columns_uses_jd_billing_period_not_payment_dates(tmp_path):
    source = tmp_path / "jd.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "com.jd.o2o.settlement.domain.dt"
    sheet.append(["订单基础信息"] * 82)
    headers = [""] * 82
    headers[10] = "下单时间"
    headers[69] = "账期"
    headers[77] = "预计付款日期"
    sheet.append(headers)
    row = [""] * 82
    row[10] = "2026-05-17 23:45:15"
    row[69] = "2026-05-24"
    row[77] = "2026-05-29"
    sheet.append(row)
    workbook.save(source)

    summary = validate_required_date_columns(
        source,
        JD_BILL_DATE_COLUMNS,
        date(2026, 5, 18),
        date(2026, 5, 24),
    )

    assert summary["com.jd.o2o.settlement.domain.dt"]["column"] == "BR"
    assert summary["com.jd.o2o.settlement.domain.dt"]["min"] == "2026-05-24"
    assert summary["com.jd.o2o.settlement.domain.dt"]["max"] == "2026-05-24"


def test_validate_min_sheet_rows_rejects_small_taobao_single_store_export(tmp_path):
    source = tmp_path / "taobao.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "销售账单明细"
    sheet.append(["账单日期"])
    for _index in range(2):
        sheet.append(["2026-05-24"])
    workbook.save(source)

    try:
        validate_min_sheet_rows(source, {"销售账单明细": 10_000})
    except ValueError as exc:
        assert "row count is too small" in str(exc)
        assert "expected at least 10000" in str(exc)
    else:
        raise AssertionError("Expected small Taobao export to fail")
