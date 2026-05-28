from __future__ import annotations

import shutil
import zipfile
from datetime import date, datetime
from pathlib import Path

from openpyxl.utils.cell import column_index_from_string
from openpyxl import load_workbook


TAOBAO_REQUIRED_SHEETS: tuple[str, ...] = (
    "全部账单汇总",
    "销售账单汇总",
    "销售账单明细",
    "激励账单",
    "账单字段说明",
)

TAOBAO_BILL_DATE_COLUMNS: dict[str, str] = {
    "全部账单汇总": "A",
    "销售账单汇总": "A",
    "销售账单明细": "D",
    "激励账单": "D",
}

JD_BILL_DATE_COLUMNS: dict[str, str] = {
    "com.jd.o2o.settlement.domain.dt": "BR",
}

EXCEL_SUFFIXES = {".xlsx", ".xlsm", ".xls"}


def ensure_unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(1, 1000):
        candidate = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Unable to find unique path for {path}")


def validate_excel(path: Path) -> None:
    if path.stat().st_size <= 0:
        raise RuntimeError(f"Excel file is empty: {path}")
    if path.suffix.lower() in {".xlsx", ".xlsm"}:
        workbook = load_workbook(path, read_only=True, data_only=True)
        workbook.close()


def validate_zip(path: Path) -> None:
    if path.stat().st_size <= 0:
        raise RuntimeError(f"Zip file is empty: {path}")
    with zipfile.ZipFile(path) as archive:
        bad_member = archive.testzip()
        if bad_member:
            raise RuntimeError(f"Zip validation failed at member: {bad_member}")


def keep_only_sheets(source: Path, output: Path, required_sheets: tuple[str, ...]) -> Path:
    workbook = load_workbook(source)
    missing = [name for name in required_sheets if name not in workbook.sheetnames]
    if missing:
        workbook.close()
        raise ValueError(f"Missing required sheets: {', '.join(missing)}")

    for sheet_name in list(workbook.sheetnames):
        if sheet_name not in required_sheets:
            del workbook[sheet_name]
    workbook._sheets = [workbook[sheet_name] for sheet_name in required_sheets]

    output.parent.mkdir(parents=True, exist_ok=True)
    output = ensure_unique_path(output)
    workbook.save(output)
    workbook.close()
    validate_excel(output)
    return output


def validate_required_date_columns(
    path: Path,
    sheet_columns: dict[str, str],
    start: date,
    end: date,
) -> dict[str, dict[str, str | int | None]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    summary: dict[str, dict[str, str | int | None]] = {}
    try:
        for sheet_name, column in sheet_columns.items():
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"Missing sheet for date validation: {sheet_name}")
            worksheet = workbook[sheet_name]
            values: list[date] = []
            outside: list[str] = []
            column_index = column_index_from_string(column)
            for offset, (raw_value,) in enumerate(
                worksheet.iter_rows(
                    min_row=2,
                    min_col=column_index,
                    max_col=column_index,
                    values_only=True,
                ),
                start=2,
            ):
                value = _coerce_date(raw_value)
                if value is None:
                    continue
                values.append(value)
                if value < start or value > end:
                    outside.append(f"{sheet_name}!{column}{offset}={value.isoformat()}")
                    if len(outside) >= 5:
                        break
            if outside:
                raise ValueError(
                    f"Date values outside expected range {start.isoformat()} to {end.isoformat()}: "
                    + ", ".join(outside)
                )
            summary[sheet_name] = {
                "column": column,
                "count": len(values),
                "min": min(values).isoformat() if values else None,
                "max": max(values).isoformat() if values else None,
            }
    finally:
        workbook.close()
    return summary


def validate_min_sheet_rows(path: Path, sheet_min_rows: dict[str, int]) -> dict[str, dict[str, int]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    summary: dict[str, dict[str, int]] = {}
    try:
        for sheet_name, min_rows in sheet_min_rows.items():
            if sheet_name not in workbook.sheetnames:
                raise ValueError(f"Missing sheet for row-count validation: {sheet_name}")
            worksheet = workbook[sheet_name]
            data_rows = max(0, worksheet.max_row - 1)
            summary[sheet_name] = {"rows": data_rows, "min_rows": min_rows}
            if data_rows < min_rows:
                raise ValueError(
                    f"{sheet_name} row count is too small for all-store Taobao export: "
                    f"{data_rows} rows, expected at least {min_rows}"
                )
    finally:
        workbook.close()
    return summary


def extract_single_excel_from_zip(zip_path: Path, output_dir: Path) -> Path:
    validate_zip(zip_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        members = [
            member
            for member in archive.infolist()
            if not member.is_dir()
            and Path(member.filename.replace("\\", "/")).suffix.lower() in EXCEL_SUFFIXES
            and "__MACOSX" not in member.filename
        ]
        if len(members) != 1:
            names = [member.filename for member in members]
            raise ValueError(f"Expected exactly one Excel file in zip, found {len(members)}: {names}")
        member = members[0]
        filename = Path(member.filename.replace("\\", "/")).name
        destination = ensure_unique_path(output_dir / filename)
        with archive.open(member) as source, destination.open("wb") as target:
            shutil.copyfileobj(source, target)
    validate_excel(destination)
    return destination


def copy_verified_file(source: Path, output: Path) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
    output = ensure_unique_path(output)
    shutil.copy2(source, output)
    suffix = output.suffix.lower()
    if suffix == ".zip":
        validate_zip(output)
    elif suffix in EXCEL_SUFFIXES:
        validate_excel(output)
    else:
        raise RuntimeError(f"Unsupported downloaded file type: {output}")
    return output


def _coerce_date(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        for candidate in (text[:10], text[:8]):
            try:
                if len(candidate) == 10:
                    return date.fromisoformat(candidate.replace("/", "-"))
                if len(candidate) == 8 and candidate.isdigit():
                    return datetime.strptime(candidate, "%Y%m%d").date()
            except ValueError:
                continue
    return None
