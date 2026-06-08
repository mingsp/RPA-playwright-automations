from __future__ import annotations

import json
import time
from urllib.parse import urljoin

import requests

from .config import QnhConfig
from .models import ExportTask


def _request(method: str, url: str, **kwargs):
    with requests.Session() as session:
        session.trust_env = False
        return session.request(method, url, **kwargs)


class QnhApiClient:
    def __init__(self, token: str, config: QnhConfig) -> None:
        self.token = token
        self.config = config

    @property
    def cookies(self) -> dict[str, str]:
        return {
            "_app_id": "3",
            "_biz_app_id": "2",
            "_et": self.token,
        }

    def _mtgsig(self, method: str, url: str, params: dict, data: dict) -> str:
        if not self.config.mtgsig_url:
            raise RuntimeError("Missing QNH_MTGSIG_URL")
        response = _request(
            "POST",
            self.config.mtgsig_url,
            headers={"Content-Type": "application/json"},
            json={"method": method, "url": url, "params": params, "data": data},
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, dict) and isinstance(payload.get("mtgsig"), str):
            return payload["mtgsig"]
        if isinstance(payload, str):
            return payload
        raise RuntimeError(f"Unknown mtgsig response shape: {payload!r}")

    def get_poi_info(self) -> dict[int, str]:
        url = "https://qnh.meituan.com/api/v1/common/poi/queryCityPoiListWithPermission"
        params = {"yodaReady": "h5", "csecplatform": "4", "csecversion": "3.2.0"}
        data = {"entityTypes": [3, 6], "excludeWarehouseBindingStore": True}
        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "mtgsig": self._mtgsig("POST", url, params, data),
        }
        response = _request(
            "POST",
            url,
            headers=headers,
            cookies=self.cookies,
            params=params,
            data=json.dumps(data, separators=(",", ":")),
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if "data" not in payload:
            raise RuntimeError("POI response does not contain data")

        poi_dict: dict[int, str] = {}
        for city in payload["data"]:
            for poi in city.get("poiList", []):
                poi_dict[int(poi["poiId"])] = poi["poiName"]
        return poi_dict

    def submit_export(self, poi_id: int, start_date: str, end_date: str) -> dict:
        url = "https://qnh.meituan.com/goldengateway/empower/generic/table/download"
        params = {"yodaReady": "h5", "csecplatform": "4", "csecversion": "4.1.1"}
        payload = {
            "viewCode": self.config.export_view_code,
            "param": {
                "endDate": end_date,
                "page": 1,
                "pageSize": 10,
                "absenceReason": [2, 3, 5],
                "channelList": [],
                "startDate": start_date,
                "poiIds": [poi_id],
                "categoryList": [],
                "firstCategoryIds": [],
                "secondCategoryIds": [],
                "thirdCategoryIds": [],
                "categoryType": 2,
                "selectedCategoryType": [2],
                "dateType": "c",
                "productLabel": [],
                "exportBtnId": self.config.export_view_code,
            },
        }
        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "User-Agent": "Mozilla/5.0",
            "mtgsig": self._mtgsig("POST", url, params, payload),
        }
        response = _request(
            "POST",
            url,
            headers=headers,
            cookies=self.cookies,
            params=params,
            data=json.dumps(payload, separators=(",", ":")),
            timeout=15,
        )
        response.raise_for_status()
        return response.json()

    def get_all_export_info(self) -> list[ExportTask]:
        url = "https://qnh.meituan.com/api/v1/task/queryTasks"
        params = {"yodaReady": "h5", "csecplatform": "4", "csecversion": "4.1.1"}
        headers = {
            "Content-Type": "application/json;charset=UTF-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        }
        today_dot = time.strftime("%Y.%m.%d")
        today_ymd = time.strftime("%Y%m%d")
        tasks: list[ExportTask] = []
        page = 1
        page_size = 50

        while True:
            payload = {
                "queryType": "TAB_DOWNLOAD",
                "date": [today_dot, today_dot],
                "pageSize": page_size,
                "_t": int(time.time() * 1000),
                "startTime": today_ymd,
                "endTime": today_ymd,
                "page": page,
                "taskMode": "",
            }
            signed_headers = dict(headers)
            signed_headers["mtgsig"] = self._mtgsig("POST", url, params, payload)
            response = _request(
                "POST",
                url,
                headers=signed_headers,
                cookies=self.cookies,
                params=params,
                data=json.dumps(payload, separators=(",", ":")),
                timeout=15,
            )
            response.raise_for_status()
            response_payload = response.json()
            if not response_payload.get("success"):
                raise RuntimeError(f"queryTasks failed: {response_payload.get('msg', 'unknown error')}")

            data = response_payload.get("data") or {}
            for task in data.get("list", []):
                link = task.get("oprLinkUrl")
                if link and not link.startswith("http"):
                    link = urljoin("https://qnh.meituan.com", link)
                tasks.append(
                    ExportTask(
                        task_name=task.get("taskName"),
                        executing_state=task.get("executingState"),
                        op_time=task.get("opTime"),
                        download_url=link,
                    )
                )

            total = int(data.get("total", 0))
            if page * page_size >= total:
                break
            page += 1
            time.sleep(1)

        return tasks

    def download_excel(self, url: str, save_path) -> bool:
        response = _request(
            "GET",
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            cookies=self.cookies,
            stream=True,
            timeout=60,
        )
        response.raise_for_status()
        save_path.parent.mkdir(parents=True, exist_ok=True)
        with save_path.open("wb") as file:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)
        return True
