from __future__ import annotations

from pathlib import Path

from .config import DEFAULT_CONFIG, QnhConfig
from .processor import (
    AbsenceWorkbookWriter,
    clean_numeric_value,
    extract_date_range_from_filename,
    process_and_deduplicate_data,
)
from .repository import QnhRepository


def write(file_path: str | Path, db_record, conn=None, config: QnhConfig = DEFAULT_CONFIG) -> bool:
    repository = QnhRepository(config)
    writer = AbsenceWorkbookWriter(config, repository)
    return writer.write(file_path, db_record, conn=conn)
