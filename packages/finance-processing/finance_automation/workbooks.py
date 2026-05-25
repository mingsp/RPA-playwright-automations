from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from openpyxl import load_workbook


TAOBAO_REQUIRED_SHEETS: tuple[str, ...] = (
    "全部账单汇总",
    "销售账单汇总",
    "销售账单明细",
    "激励账单",
    "账单字段说明",
)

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

