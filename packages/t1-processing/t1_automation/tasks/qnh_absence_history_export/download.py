from __future__ import annotations

from pathlib import Path

from .api import QnhApiClient
from .config import DEFAULT_CONFIG, QnhConfig
from .dates import ymd_to_dash
from .matching import filter_valid_tasks, find_task_in_time_range
from .processor import check_excel_store
from .repository import QnhRepository
from .write_database import write


def _display_date(value) -> str:
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    text = str(value)
    if len(text) == 8 and text.isdigit():
        return ymd_to_dash(text)
    return text


def get_all_export_info(et: str, config: QnhConfig = DEFAULT_CONFIG):
    return QnhApiClient(et, config).get_all_export_info()


def query_recent_failed_status(config: QnhConfig = DEFAULT_CONFIG):
    return QnhRepository(config).query_pending_records()


def download_protected_excel(url: str, save_path: str | Path, et: str, config: QnhConfig = DEFAULT_CONFIG) -> bool:
    return QnhApiClient(et, config).download_excel(url, Path(save_path))


def main(et: str, config: QnhConfig = DEFAULT_CONFIG) -> dict:
    repo = QnhRepository(config)
    client = QnhApiClient(et, config)

    raw_task_list = client.get_all_export_info()
    print(f"获取到 {len(raw_task_list)} 条原始任务列表", flush=True)

    db_records = repo.query_pending_records()
    print(f"获取到 {len(db_records)} 条数据库记录", flush=True)

    task_list = filter_valid_tasks(raw_task_list, db_records)
    print(f"过滤后剩余 {len(task_list)} 条任务列表", flush=True)

    if not db_records:
        print("没有需要处理的记录", flush=True)
        return {"success": True, "stores": []}

    stores: list[dict] = []
    conn = repo.connect()
    try:
        for db_record in db_records:
            print(f"==== 处理记录: {db_record.store} ====", flush=True)
            try:
                matched_task = find_task_in_time_range(db_record, task_list)
                if matched_task is None:
                    print("未找到匹配的任务", flush=True)
                    stores.append({"store": db_record.store, "status": "failed", "error": "未找到匹配的任务"})
                    continue

                print(f"匹配任务状态: {matched_task.executing_state}", flush=True)
                if matched_task.executing_state != "已完成" or not matched_task.download_url:
                    print("任务状态不符合下载条件", flush=True)
                    stores.append({"store": db_record.store, "status": "failed", "error": "任务状态不符合下载条件"})
                    continue

                save_path = Path(config.download_dir) / (
                    f"{db_record.store}_{db_record.remark}历史缺勤数据_"
                    f"{_display_date(db_record.start_date)}-{_display_date(db_record.end_date)}.xlsx"
                )

                if not client.download_excel(matched_task.download_url, save_path):
                    print("文件下载失败", flush=True)
                    stores.append({"store": db_record.store, "status": "failed", "error": "文件下载失败"})
                    continue

                if not check_excel_store(save_path, db_record.store):
                    print("店铺名称不匹配，标记数据不一致", flush=True)
                    repo.update_matched_record(db_record, matched_task.executing_state, matched_task.download_url, "表中数据不一致")
                    stores.append({"store": db_record.store, "status": "failed", "error": "店铺名称不匹配"})
                    continue

                print("店铺名校验通过", flush=True)
                repo.update_matched_record(db_record, matched_task.executing_state, matched_task.download_url, "正在处理")

                if not write(save_path, db_record, conn=conn, config=config):
                    print("数据写入失败", flush=True)
                    stores.append({"store": db_record.store, "status": "failed", "error": "数据写入失败"})
                    continue

                print("数据写入成功", flush=True)
                stores.append({"store": db_record.store, "status": "success", "file": str(save_path)})
            except Exception as exc:
                print(f"处理记录失败: {exc}", flush=True)
                stores.append({"store": db_record.store, "status": "failed", "error": str(exc)})
    finally:
        conn.close()

    all_success = all(item["status"] == "success" for item in stores)
    print(f"所有记录处理完成，最终结果: {'成功' if all_success else '失败'}", flush=True)
    return {"success": all_success, "stores": stores}
