from __future__ import annotations

import time
from datetime import datetime

from .api import QnhApiClient
from .config import DEFAULT_CONFIG, QnhConfig
from .dates import get_export_date_range as _get_export_date_range
from .repository import QnhRepository


def get_export_date_range():
    result = _get_export_date_range()
    return result.start_ymd, result.end_ymd, result.remark


def get_poi_info(et: str, config: QnhConfig = DEFAULT_CONFIG) -> dict[int, str]:
    return QnhApiClient(et, config).get_poi_info()


def export_data(et: str, poi_id: int, start_date: str, end_date: str, config: QnhConfig = DEFAULT_CONFIG):
    return QnhApiClient(et, config).submit_export(poi_id, start_date, end_date)


def main(et: str, config: QnhConfig = DEFAULT_CONFIG) -> dict:
    repo = QnhRepository(config)
    client = QnhApiClient(et, config)
    poi_dict = client.get_poi_info()
    if not poi_dict:
        print("未获取到门店列表，程序终止", flush=True)
        return {"success": False, "stores": []}

    print(f"共获取到 {len(poi_dict)} 个门店", flush=True)
    start_date, end_date, remark = get_export_date_range()
    print(f"导出区间: {start_date} ~ {end_date}, remark={remark}", flush=True)

    stores: list[dict] = []
    for poi_id, poi_name in poi_dict.items():
        try:
            if repo.has_successful_record(poi_name, start_date, end_date):
                print(f"{poi_name} 已入库成功，跳过", flush=True)
                stores.append({"store": poi_name, "status": "skipped"})
                continue

            print(f"{poi_name} 无入库成功记录，执行导出", flush=True)
            export_before_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            time.sleep(3)
            client.submit_export(poi_id, start_date, end_date)
            time.sleep(3)
            export_after_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            repo.insert_export_status(
                poi_name,
                start_date,
                end_date,
                export_before_time,
                export_after_time,
                remark,
            )
            print(f"{poi_name} 导出成功，状态表已写入", flush=True)
            stores.append({"store": poi_name, "status": "submitted"})
            time.sleep(1)
        except Exception as exc:
            print(f"{poi_name} 导出失败: {exc}", flush=True)
            stores.append({"store": poi_name, "status": "failed", "error": str(exc)})

    return {"success": all(item["status"] != "failed" for item in stores), "stores": stores}
