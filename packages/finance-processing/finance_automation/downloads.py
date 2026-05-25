from __future__ import annotations

import shutil
import time
import urllib.request
from pathlib import Path

from .workbooks import EXCEL_SUFFIXES, validate_excel, validate_zip


TEMP_DOWNLOAD_SUFFIXES = {".crdownload", ".download", ".part", ".tmp"}
VALID_DOWNLOAD_SUFFIXES = EXCEL_SUFFIXES | {".zip"}


def snapshot_files(directory: Path) -> dict[str, tuple[int, float]]:
    directory.mkdir(parents=True, exist_ok=True)
    return {
        str(path): (path.stat().st_size, path.stat().st_mtime)
        for path in directory.iterdir()
        if path.is_file()
    }


def validate_download(path: Path) -> None:
    suffix = path.suffix.lower()
    if suffix == ".zip":
        validate_zip(path)
    elif suffix in EXCEL_SUFFIXES:
        validate_excel(path)
    else:
        raise RuntimeError(f"Unsupported downloaded file type: {path}")


def new_download_candidates(directory: Path, before: dict[str, tuple[int, float]]) -> list[Path]:
    candidates: list[Path] = []
    for path in directory.iterdir():
        if not path.is_file() or path.suffix.lower() in TEMP_DOWNLOAD_SUFFIXES:
            continue
        if path.suffix.lower() not in VALID_DOWNLOAD_SUFFIXES:
            continue
        prior = before.get(str(path))
        stat = path.stat()
        if prior is None or stat.st_mtime > prior[1] + 0.1 or stat.st_size != prior[0]:
            candidates.append(path)
    return sorted(candidates, key=lambda item: item.stat().st_mtime, reverse=True)


def wait_for_new_download(directory: Path, before: dict[str, tuple[int, float]], timeout_seconds: int) -> Path:
    deadline = time.monotonic() + timeout_seconds
    last_size: dict[str, int] = {}
    stable_count: dict[str, int] = {}
    while time.monotonic() < deadline:
        temp_files = [
            path
            for path in directory.iterdir()
            if path.is_file() and path.suffix.lower() in TEMP_DOWNLOAD_SUFFIXES
        ]
        if not temp_files:
            for path in new_download_candidates(directory, before):
                size = path.stat().st_size
                key = str(path)
                stable_count[key] = stable_count.get(key, 0) + 1 if last_size.get(key) == size else 1
                last_size[key] = size
                if stable_count[key] >= 2:
                    validate_download(path)
                    return path
        time.sleep(3)
    raise TimeoutError(f"No completed download found in {directory} within {timeout_seconds}s")


def move_to_staging(downloaded: Path, staging_dir: Path, filename: str | None = None) -> Path:
    staging_dir.mkdir(parents=True, exist_ok=True)
    target = staging_dir / (filename or downloaded.name)
    if target.exists():
        target = staging_dir / f"{target.stem}_{int(time.time())}{target.suffix}"
    shutil.move(str(downloaded), target)
    validate_download(target)
    return target


def download_url_to_file(url: str, target: Path, timeout_seconds: int) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target = target.with_name(f"{target.stem}_{int(time.time())}{target.suffix}")
    with urllib.request.urlopen(url, timeout=timeout_seconds) as response, target.open("wb") as output:
        shutil.copyfileobj(response, output)
    validate_download(target)
    return target
