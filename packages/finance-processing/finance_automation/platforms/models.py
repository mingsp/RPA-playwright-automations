from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass(frozen=True)
class ExportedFile:
    platform: str
    raw_file: Path
    final_file: Path
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PendingExport:
    platform: str
    page: Any
    collect: Callable[[], ExportedFile | None]
