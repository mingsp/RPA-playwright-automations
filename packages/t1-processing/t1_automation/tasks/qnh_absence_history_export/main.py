from __future__ import annotations

import time
from datetime import datetime

from . import download, export_data
from .config import DEFAULT_CONFIG, QnhConfig
from .models import TaskRunResult
from .repository import QnhRepository


def main(skip_wait: bool = False, config: QnhConfig = DEFAULT_CONFIG) -> TaskRunResult:
    started_at = datetime.now().isoformat(timespec="seconds")
    rounds: list[dict] = []
    errors: list[str] = []

    token = QnhRepository(config).get_token()
    if not token:
        finished_at = datetime.now().isoformat(timespec="seconds")
        return TaskRunResult(False, started_at, finished_at, errors=["未获取到牵牛花 _et cookie"])

    print("已获取牵牛花 cookies，开始执行影刀迁移流程", flush=True)

    for round_index in range(2):
        round_no = round_index + 1
        print(f"开始第 {round_no} 轮导出", flush=True)
        export_result = export_data.main(token, config=config)
        rounds.append({"round": round_no, "phase": "export", **export_result})
        if not export_result.get("success"):
            errors.append(f"第 {round_no} 轮导出存在失败")

        if not skip_wait:
            print("固定等待 60 秒", flush=True)
            time.sleep(60)

        print(f"开始第 {round_no} 轮下载入库", flush=True)
        download_result = download.main(token, config=config)
        rounds.append({"round": round_no, "phase": "download", **download_result})
        if not download_result.get("success"):
            errors.append(f"第 {round_no} 轮下载入库存在失败")

        if round_index == 0 and not skip_wait:
            print("固定等待 2 秒", flush=True)
            time.sleep(2)

    finished_at = datetime.now().isoformat(timespec="seconds")
    return TaskRunResult(success=not errors, started_at=started_at, finished_at=finished_at, rounds=rounds, errors=errors)
