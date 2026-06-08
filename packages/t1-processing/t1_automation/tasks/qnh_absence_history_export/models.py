from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class ExportTask:
    task_name: str | None
    executing_state: str | None
    op_time: str | None
    download_url: str | None


@dataclass(frozen=True)
class StatusRecord:
    data_source_name: str
    store: str
    start_date: Any
    end_date: Any
    data_storage_status: str | None
    create_time: Any
    export_before_time: Any
    export_after_time: Any
    remark: str


@dataclass
class StoreResult:
    store: str
    status: str
    message: str = ""


@dataclass
class TaskRunResult:
    success: bool
    started_at: str
    finished_at: str
    rounds: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
