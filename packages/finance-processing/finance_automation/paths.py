from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .dates import week_label


DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[1] / "outputs"


def default_output_dir() -> Path:
    configured = os.environ.get("SPANAI_FINANCE_OUTPUT_DIR")
    return Path(configured) if configured else DEFAULT_OUTPUT_DIR

PLATFORM_FILE_STEMS = {
    "taobao": "taobao_flash",
    "jd": "jd_seconds",
    "douyin": "douyin_laike",
}


@dataclass(frozen=True)
class DeliveryPaths:
    output_root: Path
    start: date
    end: date

    @property
    def week_dir(self) -> Path:
        return self.output_root / "exports" / week_label(self.start, self.end)

    @property
    def staging_dir(self) -> Path:
        return self.week_dir / "_staging"

    @property
    def manifest_path(self) -> Path:
        return self.week_dir / "manifest.json"

    def final_file(self, platform: str, suffix: str) -> Path:
        stem = PLATFORM_FILE_STEMS[platform]
        return self.week_dir / f"{stem}_{week_label(self.start, self.end)}{suffix}"

    def prepare(self) -> None:
        self.week_dir.mkdir(parents=True, exist_ok=True)
        self.staging_dir.mkdir(parents=True, exist_ok=True)
