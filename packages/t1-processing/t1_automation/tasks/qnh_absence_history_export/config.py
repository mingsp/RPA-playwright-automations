from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MysqlConfig:
    host: str = os.environ.get("QNH_ABSENCE_DB_HOST", "")
    user: str = os.environ.get("QNH_ABSENCE_DB_USER", "")
    password: str = os.environ.get("QNH_ABSENCE_DB_PASSWORD", "")
    database: str = os.environ.get("QNH_ABSENCE_DB_NAME", "qnh_data")
    charset: str = os.environ.get("QNH_ABSENCE_DB_CHARSET", "utf8mb4")


@dataclass(frozen=True)
class QnhConfig:
    mysql: MysqlConfig = MysqlConfig()
    download_dir: Path = Path(os.environ.get("QNH_ABSENCE_DOWNLOAD_DIR", "outputs/qnh_absence_history_export/downloads"))
    mtgsig_url: str = os.environ.get("QNH_MTGSIG_URL", "")
    task_name: str = "导出历史缺勤"
    data_source_name: str = "缺勤商品-新"
    export_view_code: str = "qnh_goods_history_absence_list_new_v1"
    target_table: str = "data_goods_history_absence_cycle"


DEFAULT_CONFIG = QnhConfig()
