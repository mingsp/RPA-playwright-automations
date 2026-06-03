from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import pymysql
import requests


TASK_ID = "finance-delivery-fee-export"
DEFAULT_SHEET_NAME = "配送数据"
DEFAULT_CHARSET = "utf8mb4"


@dataclass(frozen=True)
class DeliveryFeeWindow:
    run_date: date
    month_start: date
    cutoff_date: date


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    user: str
    password: str
    database: str
    port: int = 3306
    charset: str = DEFAULT_CHARSET


@dataclass(frozen=True)
class DingTalkConfig:
    app_key: str
    app_secret: str
    robot_code: str
    open_conversation_id: str


@dataclass(frozen=True)
class DeliveryFeeConfig:
    output_root: Path
    db: DatabaseConfig
    dingtalk: DingTalkConfig | None = None
    delivery_enabled: bool = False
    run_date: date | None = None


@dataclass
class DeliveryResult:
    enabled: bool
    status: str
    target_route: str = "finance-delivery-fee-dingtalk"
    response: dict[str, Any] | None = None
    error: str | None = None


@dataclass
class DeliveryFeeManifest:
    task_id: str
    status: str
    run_date: str
    month_start: str
    cutoff_date: str
    output_file: str
    row_count: int
    delivery: DeliveryResult
    generated_at: str = field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    )

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")


def calculate_delivery_fee_window(run_date: date | None = None) -> DeliveryFeeWindow:
    current = run_date or datetime.now(ZoneInfo("Asia/Shanghai")).date()
    cutoff = current - timedelta(days=2)
    return DeliveryFeeWindow(run_date=current, month_start=cutoff.replace(day=1), cutoff_date=cutoff)


def build_delivery_fee_sql() -> str:
    return """
SELECT
    store_name AS `门店名称`,
    SUM(dlvy_ord_cnt_current) AS `配送订单数`,
    SUM(poi_shipping_base_fee_current) AS `基础配送费`
FROM delivery_analysis_data
WHERE date >= %s AND date <= %s
  AND channel = '全渠道'
GROUP BY store_name
"""


def query_delivery_fee_data(config: DatabaseConfig, window: DeliveryFeeWindow) -> pd.DataFrame:
    conn = pymysql.connect(
        host=config.host,
        port=config.port,
        user=config.user,
        password=config.password,
        database=config.database,
        charset=config.charset,
    )
    try:
        return pd.read_sql(
            build_delivery_fee_sql(),
            conn,
            params=(window.month_start.isoformat(), window.cutoff_date.isoformat()),
        )
    finally:
        conn.close()


def delivery_fee_output_path(output_root: Path, window: DeliveryFeeWindow) -> Path:
    output_dir = output_root / "delivery-fee" / f"{window.month_start:%Y-%m-%d}_{window.cutoff_date:%Y-%m-%d}"
    return output_dir / f"美团配送数据_{window.run_date:%Y-%m-%d}.xlsx"


def write_delivery_fee_workbook(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        df.to_excel(writer, sheet_name=DEFAULT_SHEET_NAME, index=False)
    return path


def get_dingtalk_access_token(config: DingTalkConfig) -> str:
    response = requests.get(
        "https://oapi.dingtalk.com/gettoken",
        params={"appkey": config.app_key, "appsecret": config.app_secret},
        timeout=30,
    )
    payload = response.json()
    if "access_token" not in payload:
        raise RuntimeError(f"DingTalk token response missing access_token: {payload}")
    return payload["access_token"]


def upload_dingtalk_file(config: DingTalkConfig, file_path: Path, access_token: str) -> str:
    with file_path.open("rb") as file_obj:
        response = requests.post(
            "https://oapi.dingtalk.com/media/upload",
            params={"access_token": access_token},
            files={"media": file_obj},
            data={"type": "file"},
            timeout=120,
        )
    payload = response.json()
    if "media_id" not in payload:
        raise RuntimeError(f"DingTalk upload response missing media_id: {payload}")
    return payload["media_id"]


def send_dingtalk_file(config: DingTalkConfig, file_path: Path) -> dict[str, Any]:
    access_token = get_dingtalk_access_token(config)
    media_id = upload_dingtalk_file(config, file_path, access_token)
    msg_param = {
        "mediaId": media_id,
        "fileName": file_path.name,
        "fileType": file_path.suffix.lstrip(".") or "xlsx",
    }
    response = requests.post(
        "https://api.dingtalk.com/v1.0/robot/groupMessages/send",
        headers={
            "x-acs-dingtalk-access-token": access_token,
            "Content-Type": "application/json",
        },
        data=json.dumps(
            {
                "msgParam": json.dumps(msg_param, ensure_ascii=False),
                "msgKey": "sampleFile",
                "openConversationId": config.open_conversation_id,
                "robotCode": config.robot_code,
            },
            ensure_ascii=False,
        ),
        timeout=120,
    )
    return response.json()


def run_delivery_fee_export(config: DeliveryFeeConfig) -> DeliveryFeeManifest:
    window = calculate_delivery_fee_window(config.run_date)
    df = query_delivery_fee_data(config.db, window)
    output_file = write_delivery_fee_workbook(df, delivery_fee_output_path(config.output_root, window))

    delivery = DeliveryResult(enabled=config.delivery_enabled, status="skipped")
    if config.delivery_enabled:
        if config.dingtalk is None:
            delivery = DeliveryResult(enabled=True, status="failed", error="DingTalk config is required.")
        else:
            try:
                delivery = DeliveryResult(
                    enabled=True,
                    status="success",
                    response=send_dingtalk_file(config.dingtalk, output_file),
                )
            except Exception as exc:  # pragma: no cover - network path is tested with monkeypatch.
                delivery = DeliveryResult(enabled=True, status="failed", error=str(exc))

    status = "success" if delivery.status in {"skipped", "success"} else "failed"
    return DeliveryFeeManifest(
        task_id=TASK_ID,
        status=status,
        run_date=window.run_date.isoformat(),
        month_start=window.month_start.isoformat(),
        cutoff_date=window.cutoff_date.isoformat(),
        output_file=str(output_file),
        row_count=len(df),
        delivery=delivery,
    )


def config_from_env(
    *,
    output_root: Path | None = None,
    run_date: date | None = None,
    delivery_enabled: bool = False,
) -> DeliveryFeeConfig:
    root = output_root or Path(os.environ.get("SPANAI_FINANCE_OUTPUT_DIR", Path.cwd() / "outputs"))
    db = DatabaseConfig(
        host=_required_env("SPANAI_DELIVERY_FEE_DB_HOST"),
        port=int(os.environ.get("SPANAI_DELIVERY_FEE_DB_PORT", "3306")),
        user=_required_env("SPANAI_DELIVERY_FEE_DB_USER"),
        password=_required_env("SPANAI_DELIVERY_FEE_DB_PASSWORD"),
        database=_required_env("SPANAI_DELIVERY_FEE_DB_NAME"),
        charset=os.environ.get("SPANAI_DELIVERY_FEE_DB_CHARSET", DEFAULT_CHARSET),
    )

    dingtalk = None
    if delivery_enabled:
        dingtalk = DingTalkConfig(
            app_key=_required_env("SPANAI_DELIVERY_FEE_DINGTALK_APP_KEY"),
            app_secret=_required_env("SPANAI_DELIVERY_FEE_DINGTALK_APP_SECRET"),
            robot_code=_required_env("SPANAI_DELIVERY_FEE_DINGTALK_ROBOT_CODE"),
            open_conversation_id=_required_env("SPANAI_DELIVERY_FEE_DINGTALK_OPEN_CONVERSATION_ID"),
        )

    return DeliveryFeeConfig(output_root=root, db=db, dingtalk=dingtalk, delivery_enabled=delivery_enabled, run_date=run_date)


def _required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is required for delivery fee export.")
    return value
