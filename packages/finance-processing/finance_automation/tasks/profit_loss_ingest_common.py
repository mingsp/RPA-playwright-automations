from __future__ import annotations

import json
import os
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pymysql
import requests


DEFAULT_CHARSET = "utf8mb4"
DEFAULT_POITYPE_MAP = {0: "总部", 1: "加盟商"}
DEFAULT_PROFIT_LOSS_DAYS = 33
DEFAULT_PROFIT_LOSS_END_LAG_DAYS = 2
DEFAULT_PROFIT_LOSS_DATE_DELAY_SECONDS = 3


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    user: str
    password: str
    database: str
    port: int = 3306
    charset: str = DEFAULT_CHARSET


@dataclass(frozen=True)
class QnhApiConfig:
    et: str
    mtgsig_url: str
    cdp_endpoint: str | None = None
    request_delay_seconds: float = 1
    page_size: int = 50
    timeout_seconds: int = 60


@dataclass(frozen=True)
class CookieStoreConfig:
    host: str
    user: str
    password: str
    database: str
    account: str
    table: str = "qnh_cookies_data"
    platform: str = "牵牛花"
    port: int = 3306
    charset: str = DEFAULT_CHARSET
    date_column: str = "date"
    cookie_column: str | None = None


@dataclass(frozen=True)
class IngestRunConfig:
    db: DatabaseConfig
    api: QnhApiConfig
    output_root: Path
    run_date: date | None = None
    days: int = DEFAULT_PROFIT_LOSS_DAYS
    target_date: date | None = None
    allow_short_window: bool = False
    poitypes: tuple[int, ...] = (0, 1)
    retention_months: int = 6
    scope_delay_seconds: float = 2
    date_delay_seconds: float = 3


@dataclass(frozen=True)
class ColumnDef:
    name: str
    sql_type: str
    comment: str
    source_code: str | None = None
    display: bool = False


@dataclass(frozen=True)
class ProfitLossTaskDefinition:
    task_id: str
    table_name: str
    table_comment: str
    view_code: str
    channel_ids: tuple[str, ...]
    columns: tuple[ColumnDef, ...]
    unique_columns: tuple[str, ...]
    index_columns: tuple[str, ...]

    @property
    def selected_data_codes(self) -> list[str]:
        codes: list[str] = ["poi_name", "poi_id"]
        for column in self.columns:
            if column.source_code and column.source_code not in codes:
                codes.append(column.source_code)
        return codes


@dataclass
class ScopeResult:
    date: str
    poitype: str
    fetched_rows: int
    deleted_rows: int
    inserted_rows: int
    status: str = "success"
    error: str | None = None


@dataclass
class IngestManifest:
    task_id: str
    status: str
    table_name: str
    database: str
    run_date: str
    dates: list[str]
    total_fetched_rows: int
    total_deleted_rows: int
    total_inserted_rows: int
    scopes: list[ScopeResult]
    generated_at: str = field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    )

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")


def config_from_file(
    path: Path,
    *,
    output_root: Path | None = None,
    run_date: date | None = None,
    target_date: date | None = None,
    days: int | None = None,
) -> IngestRunConfig:
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    db_payload = payload["database"]
    api_payload = payload["qnh_api"]
    cookie_store_payload = payload.get("cookie_store")
    run_payload = payload.get("run", {})
    cdp_endpoint = api_payload.get("cdp_endpoint") or os.environ.get("SPANAI_QNH_CDP_ENDPOINT")
    et = api_payload.get("et") or os.environ.get("SPANAI_QNH_ET")
    if not et and cookie_store_payload:
        et = read_qnh_et_from_cookie_store(_cookie_store_from_payload(cookie_store_payload))
    if not et and cdp_endpoint:
        et = read_qnh_et_cookie(cdp_endpoint)
    if not et:
        raise RuntimeError(
            "QNH _et cookie is required. Set qnh_api.et, cookie_store, SPANAI_QNH_ET, "
            "SPANAI_QNH_COOKIE_DB_HOST, or qnh_api.cdp_endpoint."
        )
    return IngestRunConfig(
        output_root=output_root or Path(payload.get("output_root", Path.cwd() / "outputs")),
        db=DatabaseConfig(
            host=db_payload["host"],
            port=int(db_payload.get("port", 3306)),
            user=db_payload["user"],
            password=db_payload["password"],
            database=db_payload["database"],
            charset=db_payload.get("charset", DEFAULT_CHARSET),
        ),
        api=QnhApiConfig(
            et=et,
            mtgsig_url=api_payload.get("mtgsig_url") or _required_env("SPANAI_QNH_MTGSIG_URL"),
            cdp_endpoint=cdp_endpoint,
            request_delay_seconds=float(api_payload.get("request_delay_seconds", 1)),
            page_size=int(api_payload.get("page_size", 50)),
            timeout_seconds=int(api_payload.get("timeout_seconds", 60)),
        ),
        run_date=run_date,
        target_date=target_date,
        days=days if days is not None else int(run_payload.get("days", DEFAULT_PROFIT_LOSS_DAYS)),
        allow_short_window=bool(run_payload.get("allow_short_window", False)),
        poitypes=tuple(int(value) for value in run_payload.get("poitypes", [0, 1])),
        retention_months=int(run_payload.get("retention_months", 6)),
        scope_delay_seconds=float(run_payload.get("scope_delay_seconds", 2)),
        date_delay_seconds=float(run_payload.get("date_delay_seconds", DEFAULT_PROFIT_LOSS_DATE_DELAY_SECONDS)),
    )


def config_from_env(
    *,
    output_root: Path | None = None,
    run_date: date | None = None,
    target_date: date | None = None,
    days: int | None = None,
) -> IngestRunConfig:
    cdp_endpoint = os.environ.get("SPANAI_QNH_CDP_ENDPOINT")
    et = os.environ.get("SPANAI_QNH_ET")
    cookie_store = _cookie_store_from_env()
    if not et and cookie_store:
        et = read_qnh_et_from_cookie_store(cookie_store)
    if not et and cdp_endpoint:
        et = read_qnh_et_cookie(cdp_endpoint)
    if not et:
        raise RuntimeError(
            "SPANAI_QNH_ET, SPANAI_QNH_COOKIE_DB_HOST, or SPANAI_QNH_CDP_ENDPOINT is required "
            "for profit loss ingest."
        )
    return IngestRunConfig(
        output_root=output_root or Path(os.environ.get("SPANAI_FINANCE_OUTPUT_DIR", Path.cwd() / "outputs")),
        db=DatabaseConfig(
            host=_required_env("SPANAI_PROFIT_LOSS_DB_HOST"),
            port=int(os.environ.get("SPANAI_PROFIT_LOSS_DB_PORT", "3306")),
            user=_required_env("SPANAI_PROFIT_LOSS_DB_USER"),
            password=_required_env("SPANAI_PROFIT_LOSS_DB_PASSWORD"),
            database=_required_env("SPANAI_PROFIT_LOSS_DB_NAME"),
            charset=os.environ.get("SPANAI_PROFIT_LOSS_DB_CHARSET", DEFAULT_CHARSET),
        ),
        api=QnhApiConfig(
            et=et,
            mtgsig_url=_required_env("SPANAI_QNH_MTGSIG_URL"),
            cdp_endpoint=cdp_endpoint,
            request_delay_seconds=float(os.environ.get("SPANAI_QNH_REQUEST_DELAY_SECONDS", "1")),
            page_size=int(os.environ.get("SPANAI_QNH_PAGE_SIZE", "50")),
            timeout_seconds=int(os.environ.get("SPANAI_QNH_TIMEOUT_SECONDS", "60")),
        ),
        run_date=run_date,
        target_date=target_date,
        days=days if days is not None else int(os.environ.get("SPANAI_PROFIT_LOSS_DAYS", str(DEFAULT_PROFIT_LOSS_DAYS))),
        allow_short_window=_env_bool("SPANAI_PROFIT_LOSS_ALLOW_SHORT_WINDOW"),
        poitypes=tuple(int(value.strip()) for value in os.environ.get("SPANAI_PROFIT_LOSS_POITYPES", "0,1").split(",")),
        retention_months=int(os.environ.get("SPANAI_PROFIT_LOSS_RETENTION_MONTHS", "6")),
        scope_delay_seconds=float(os.environ.get("SPANAI_PROFIT_LOSS_SCOPE_DELAY_SECONDS", "2")),
        date_delay_seconds=float(
            os.environ.get("SPANAI_PROFIT_LOSS_DATE_DELAY_SECONDS", str(DEFAULT_PROFIT_LOSS_DATE_DELAY_SECONDS))
        ),
    )


def calculate_date_range(
    *,
    run_date: date | None = None,
    days: int = 33,
    target_date: date | None = None,
) -> list[date]:
    if target_date:
        return [target_date]
    if days < 1:
        raise ValueError("days must be greater than 0.")
    current = run_date or datetime.now(ZoneInfo("Asia/Shanghai")).date()
    end_date = current - timedelta(days=DEFAULT_PROFIT_LOSS_END_LAG_DAYS)
    return [end_date - timedelta(days=index) for index in range(days - 1, -1, -1)]


def validate_profit_loss_window(config: IngestRunConfig) -> None:
    if config.target_date:
        return
    if config.days < DEFAULT_PROFIT_LOSS_DAYS and not config.allow_short_window:
        raise ValueError(
            f"Profit loss ingest must process the rolling {DEFAULT_PROFIT_LOSS_DAYS}-day window by default. "
            "Use --target-date for a single-date repair or set allow_short_window only for explicit local smoke tests."
        )
    if config.date_delay_seconds < DEFAULT_PROFIT_LOSS_DATE_DELAY_SECONDS and not config.allow_short_window:
        raise ValueError(
            f"Profit loss ingest must wait at least {DEFAULT_PROFIT_LOSS_DATE_DELAY_SECONDS} seconds between dates "
            "for the standard rolling window. Shorter waits are only allowed for explicit local smoke tests."
        )


def poitype_name(poitype_id: int) -> str:
    return DEFAULT_POITYPE_MAP.get(poitype_id, f"类别{poitype_id}")


def parse_value(value_data: Any) -> Any:
    if value_data is None:
        return None
    if isinstance(value_data, dict) and "originValue" in value_data:
        return value_data["originValue"]
    return value_data


def build_create_table_sql(definition: ProfitLossTaskDefinition) -> str:
    column_sql = [
        "`id` int(11) NOT NULL AUTO_INCREMENT COMMENT '主键'",
    ]
    for column in definition.columns:
        column_sql.append(f"`{column.name}` {column.sql_type} COMMENT '{column.comment}'")
    keys = [
        "PRIMARY KEY (`id`)",
        f"UNIQUE KEY `uniq_scope` ({', '.join(f'`{name}`' for name in definition.unique_columns)})",
    ]
    for column_name in definition.index_columns:
        keys.append(f"KEY `idx_{column_name}` (`{column_name}`)")
    return f"""
CREATE TABLE IF NOT EXISTS `{definition.table_name}` (
    {','.join(column_sql + keys)}
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
COMMENT='{definition.table_comment}';
"""


def build_insert_sql(definition: ProfitLossTaskDefinition) -> str:
    column_names = [column.name for column in definition.columns]
    placeholders = ", ".join(["%s"] * len(column_names))
    update_columns = [name for name in column_names if name not in {"date", "store_name", "channel_name"}]
    updates = ",\n        ".join(f"`{name}` = VALUES(`{name}`)" for name in update_columns)
    return f"""
INSERT INTO `{definition.table_name}` (
    {', '.join(f'`{name}`' for name in column_names)}
) VALUES (
    {placeholders}
)
ON DUPLICATE KEY UPDATE
    {updates}
"""


def get_db_connection(config: DatabaseConfig):
    try:
        return pymysql.connect(
            host=config.host,
            port=config.port,
            user=config.user,
            password=config.password,
            database=config.database,
            charset=config.charset,
        )
    except Exception as exc:
        _xbot_print(f"数据库连接失败: {exc}")
        raise


def create_table_if_needed(conn, definition: ProfitLossTaskDefinition) -> None:
    try:
        with conn.cursor() as cursor:
            cursor.execute(build_create_table_sql(definition))
        conn.commit()
        _xbot_print(f"表 {definition.table_name} 创建或检查完成")
    except Exception as exc:
        _xbot_print(f"创建表失败: {exc}")
        raise


def delete_old_data(conn, table_name: str, months: int) -> int:
    cutoff = (datetime.now(ZoneInfo("Asia/Shanghai")) - timedelta(days=30 * months)).date()
    try:
        with conn.cursor() as cursor:
            affected_rows = cursor.execute(f"DELETE FROM `{table_name}` WHERE `date` < %s", (cutoff,))
        conn.commit()
        _xbot_print(f"已删除 {affected_rows} 条 {cutoff.isoformat()} 之前的旧数据")
        return affected_rows
    except Exception as exc:
        _xbot_print(f"删除旧数据失败: {exc}")
        conn.rollback()
        raise


def replace_scope_data(
    conn,
    definition: ProfitLossTaskDefinition,
    target_date: date,
    scope_poitype: str,
    rows: list[tuple[Any, ...]],
) -> ScopeResult:
    try:
        with conn.cursor() as cursor:
            deleted_rows = cursor.execute(
                f"DELETE FROM `{definition.table_name}` WHERE `date` = %s AND `poitype` = %s",
                (target_date, scope_poitype),
            )
            if rows:
                cursor.executemany(build_insert_sql(definition), rows)
        conn.commit()
        _xbot_print(f"已删除 {deleted_rows} 条 {target_date.strftime('%Y%m%d')} 门店类别 {scope_poitype} 的现有数据")
        if rows:
            _xbot_print(f"成功插入 {len(rows)} 条数据")
        else:
            _xbot_print("没有数据需要插入")
        return ScopeResult(
            date=target_date.isoformat(),
            poitype=scope_poitype,
            fetched_rows=len(rows),
            deleted_rows=deleted_rows,
            inserted_rows=len(rows),
        )
    except Exception as exc:
        conn.rollback()
        _xbot_print(f"插入数据失败: {exc}")
        return ScopeResult(
            date=target_date.isoformat(),
            poitype=scope_poitype,
            fetched_rows=len(rows),
            deleted_rows=0,
            inserted_rows=0,
            status="failed",
            error=str(exc),
        )


def get_mtgsig(api: QnhApiConfig, method: str, url: str, params: dict[str, Any], data: dict[str, Any]) -> str:
    response = requests.post(
        api.mtgsig_url,
        headers={"Content-Type": "application/json"},
        json={"method": method, "url": url, "params": params, "data": data},
        timeout=api.timeout_seconds,
    )
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and isinstance(payload.get("mtgsig"), str):
        return payload["mtgsig"]
    if isinstance(payload, str):
        return payload
    _xbot_print(f"错误: 未知的 mtgsig 响应格式: {payload}")
    raise RuntimeError(f"Unknown mtgsig response format: {payload}")


def read_qnh_et_cookie(cdp_endpoint: str) -> str:
    from playwright.sync_api import sync_playwright

    playwright = sync_playwright().start()
    try:
        browser = playwright.chromium.connect_over_cdp(cdp_endpoint)
        contexts = browser.contexts
        if not contexts:
            raise RuntimeError(f"No browser contexts available at {cdp_endpoint}.")
        cookies = contexts[0].cookies("https://qnh.meituan.com")
        for cookie in cookies:
            if cookie.get("name") == "_et" and cookie.get("value"):
                return cookie["value"]
        raise RuntimeError("QNH _et cookie was not found in the connected browser profile.")
    finally:
        playwright.stop()


def read_qnh_et_from_cookie_store(config: CookieStoreConfig) -> str:
    conn = pymysql.connect(
        host=config.host,
        port=config.port,
        user=config.user,
        password=config.password,
        database=config.database,
        charset=config.charset,
    )
    try:
        with conn.cursor() as cursor:
            sql = (
                f"SELECT * FROM `{config.table}` "
                f"WHERE `platform` = %s AND `account` = %s "
                f"ORDER BY `{config.date_column}` DESC LIMIT 1"
            )
            cursor.execute(sql, (config.platform, config.account))
            row = cursor.fetchone()
            if not row:
                _xbot_print("未找到匹配记录")
                raise RuntimeError(
                    f"Cookie store returned no row for platform={config.platform}, account={config.account}."
                )
            _xbot_print("找到匹配记录:")
            column_names = [column[0] for column in cursor.description]
    except pymysql.Error as exc:
        _xbot_print(f"数据库操作出错: {exc}")
        raise
    finally:
        conn.close()

    candidates: list[Any] = []
    if config.cookie_column and config.cookie_column in column_names:
        candidates.append(row[column_names.index(config.cookie_column)])
    if len(row) > 3:
        candidates.append(row[3])
    candidates.extend(row)

    for value in candidates:
        if value is None:
            continue
        et = extract_qnh_et(str(value))
        if et:
            return et
    raise RuntimeError("QNH _et was not found in the latest cookie store row.")


def extract_qnh_et(cookie_text: str) -> str | None:
    patterns = (
        r'_et"\s*:\s*"([^"]+)',
        r"'_et'\s*:\s*'([^']+)",
        r"_et=([^;,\s]+)",
    )
    for pattern in patterns:
        match = re.search(pattern, cookie_text)
        if match:
            return match.group(1)
    return None


def _cookie_store_from_payload(payload: dict[str, Any]) -> CookieStoreConfig:
    return CookieStoreConfig(
        host=payload["host"],
        port=int(payload.get("port", 3306)),
        user=payload["user"],
        password=payload["password"],
        database=payload["database"],
        table=payload.get("table", "qnh_cookies_data"),
        platform=payload.get("platform", "牵牛花"),
        account=payload["account"],
        charset=payload.get("charset", DEFAULT_CHARSET),
        date_column=payload.get("date_column", "date"),
        cookie_column=payload.get("cookie_column"),
    )


def _cookie_store_from_env() -> CookieStoreConfig | None:
    host = os.environ.get("SPANAI_QNH_COOKIE_DB_HOST")
    if not host:
        return None
    return CookieStoreConfig(
        host=host,
        port=int(os.environ.get("SPANAI_QNH_COOKIE_DB_PORT", "3306")),
        user=_required_env("SPANAI_QNH_COOKIE_DB_USER"),
        password=_required_env("SPANAI_QNH_COOKIE_DB_PASSWORD"),
        database=_required_env("SPANAI_QNH_COOKIE_DB_NAME"),
        table=os.environ.get("SPANAI_QNH_COOKIE_DB_TABLE", "qnh_cookies_data"),
        platform=os.environ.get("SPANAI_QNH_COOKIE_PLATFORM", "牵牛花"),
        account=_required_env("SPANAI_QNH_COOKIE_ACCOUNT"),
        charset=os.environ.get("SPANAI_QNH_COOKIE_DB_CHARSET", DEFAULT_CHARSET),
        date_column=os.environ.get("SPANAI_QNH_COOKIE_DATE_COLUMN", "date"),
        cookie_column=os.environ.get("SPANAI_QNH_COOKIE_COLUMN"),
    )


def get_poi_ids(api: QnhApiConfig) -> list[int]:
    cookies = {"_app_id": "3", "_biz_app_id": "2", "_et": api.et}
    headers = _headers()
    params = {"yodaReady": "h5", "csecplatform": "4", "csecversion": "3.2.0"}
    data = {"entityTypes": [3, 6], "excludeWarehouseBindingStore": True}
    url = "https://qnh.meituan.com/api/v1/common/poi/queryCityPoiListWithPermission"
    headers["mtgsig"] = get_mtgsig(api, "POST", url, params, data)
    response = requests.post(
        url,
        headers=headers,
        cookies=cookies,
        params=params,
        data=json.dumps(data, separators=(",", ":")),
        timeout=api.timeout_seconds,
    )
    response.raise_for_status()
    payload = response.json()
    if "data" not in payload:
        raise RuntimeError(f"QNH poi response missing data: {payload}")
    poi_ids: list[int] = []
    for city in payload["data"]:
        for poi in city.get("poiList", []):
            if "poiId" in poi:
                poi_ids.append(poi["poiId"])
    if not poi_ids:
        _xbot_print("没有获取到门店列表，程序结束")
        raise RuntimeError("QNH poi response returned no poi ids.")
    return poi_ids


def fetch_profit_loss_rows(
    api: QnhApiConfig,
    definition: ProfitLossTaskDefinition,
    poi_ids: list[int],
    target_date: date,
    poitype_id: int,
) -> list[tuple[Any, ...]]:
    cookies = {"_app_id": "3", "_biz_app_id": "2", "_et": api.et}
    headers = _headers()
    params = {"yodaReady": "h5", "csecplatform": "4", "csecversion": "4.1.1"}
    rows: list[tuple[Any, ...]] = []
    page = 1
    date_value = target_date.strftime("%Y%m%d")
    scope_poitype = poitype_name(poitype_id)
    url = "https://qnh.meituan.com/goldengateway/empower/component/show/queryTable"

    while True:
        _xbot_print(f"正在获取类别 {scope_poitype} 第 {page} 页数据...")
        request_payload = {
            "viewCode": definition.view_code,
            "param": {
                "poiIds": poi_ids,
                "dateType": "c",
                "startDate": date_value,
                "endDate": date_value,
                "comType": 1,
                "franchiseePerspective": poitype_id,
                "profitType": 1,
                "poiType": "2",
                "channelIds": list(definition.channel_ids),
                "page": page,
                "pageSize": api.page_size,
                "queryType": "2",
                "selectedDataCodes": definition.selected_data_codes,
            },
        }
        try:
            headers["mtgsig"] = get_mtgsig(api, "POST", url, params, request_payload)
        except Exception:
            _xbot_print("获取mtgsig失败，跳过本页")
            raise
        response = requests.post(
            url,
            headers=headers,
            cookies=cookies,
            params=params,
            data=json.dumps(request_payload, separators=(",", ":")),
            timeout=api.timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") != 0:
            _xbot_print(f"API返回错误: {payload.get('message', '未知错误')}")
            raise RuntimeError(f"QNH profit loss API failed: {payload}")

        data = payload.get("data", {})
        value_list = data.get("dataList", [])
        if not value_list:
            _xbot_print(f"日期 {date_value} 没有更多数据")
            break

        for item in value_list:
            store_name = _display_value(item, "poi_name")
            if store_name == "汇总":
                continue
            rows.append(_row_from_item(definition, item, target_date, scope_poitype))

        page_info = data.get("pageInfo", {})
        current_page = int(page_info.get("page", page))
        total = int(page_info.get("total", 0))
        has_more = bool(page_info.get("hasMore", False))
        _xbot_print(f"类别 {scope_poitype} 第 {current_page} 页获取完成，共 {len(value_list)} 条数据，总计 {total} 条数据")
        if not has_more or current_page * api.page_size >= total:
            break
        page += 1
        if api.request_delay_seconds > 0:
            time.sleep(api.request_delay_seconds)

    return rows


def run_profit_loss_ingest(config: IngestRunConfig, definition: ProfitLossTaskDefinition) -> IngestManifest:
    validate_profit_loss_window(config)
    dates = calculate_date_range(run_date=config.run_date, days=config.days, target_date=config.target_date)
    _xbot_print(f"将处理以下日期（从远到近）: {[value.strftime('%Y%m%d') for value in dates]}")
    _xbot_print(f"将处理以下门店类别: {[poitype_name(value) for value in config.poitypes]}")
    _emit_step_event(
        step_key="profit_loss_ingest_start",
        step_name="确认入库范围",
        status="running",
        business_summary=(
            f"开始处理 {definition.table_comment}，覆盖 {dates[0].isoformat()} 至 {dates[-1].isoformat()}。"
        ),
        evidence={
            "table": definition.table_name,
            "date_start": dates[0].isoformat(),
            "date_end": dates[-1].isoformat(),
            "days": len(dates),
        },
    )
    _emit_step_event(
        step_key="profit_loss_ingest_start",
        step_name="确认入库范围",
        status="success",
        business_summary=(
            f"入库范围已确认，覆盖 {dates[0].isoformat()} 至 {dates[-1].isoformat()}。"
        ),
        evidence={
            "table": definition.table_name,
            "date_start": dates[0].isoformat(),
            "date_end": dates[-1].isoformat(),
            "days": len(dates),
        },
    )
    manifest = IngestManifest(
        task_id=definition.task_id,
        status="running",
        table_name=definition.table_name,
        database=config.db.database,
        run_date=(config.run_date or datetime.now(ZoneInfo("Asia/Shanghai")).date()).isoformat(),
        dates=[value.isoformat() for value in dates],
        total_fetched_rows=0,
        total_deleted_rows=0,
        total_inserted_rows=0,
        scopes=[],
    )

    _xbot_print("连接数据库...")
    with get_db_connection(config.db) as conn:
        create_table_if_needed(conn, definition)
        _xbot_print("开始清理六个月前的旧数据...")
        delete_old_data(conn, definition.table_name, config.retention_months)
        _xbot_print("开始获取门店列表...")
        poi_ids = get_poi_ids(config.api)
        _xbot_print(f"获取到 {len(poi_ids)} 个门店")
        if not poi_ids:
            _xbot_print("没有获取到门店列表，程序结束")
            manifest.status = "failed"
            return manifest

        total_operations = len(dates) * len(config.poitypes)
        current_operation = 0

        for date_index, target in enumerate(dates):
            current_date = target.strftime("%Y%m%d")
            _xbot_print("=" * 60)
            _xbot_print(f"正在处理第 {date_index + 1}/{len(dates)} 天: {current_date}")
            _xbot_print("=" * 60)
            date_fetched_rows = 0
            date_deleted_rows = 0
            date_inserted_rows = 0
            for poitype_index, poitype_id in enumerate(config.poitypes):
                current_operation += 1
                scope_name = poitype_name(poitype_id)
                _xbot_print(f"--- 处理类别 {scope_name} ({poitype_index + 1}/{len(config.poitypes)}) ---")
                _xbot_print(f"进度: {current_operation}/{total_operations}")
                try:
                    _xbot_print(f"开始获取 {current_date} 类别 {scope_name} 的盈亏分析数据...")
                    rows = fetch_profit_loss_rows(config.api, definition, poi_ids, target, poitype_id)
                    if rows:
                        _xbot_print(f"类别 {scope_name} 共获取到 {len(rows)} 条有效数据，开始写入数据库...")
                    else:
                        _xbot_print(f"没有获取到 {current_date} 渠道 {scope_name} 的有效数据")
                    _xbot_print(f"删除 {current_date} 类别 {scope_name} 的现有数据...")
                    result = replace_scope_data(conn, definition, target, scope_name, rows)
                except Exception as exc:
                    result = ScopeResult(
                        date=target.isoformat(),
                        poitype=scope_name,
                        fetched_rows=0,
                        deleted_rows=0,
                        inserted_rows=0,
                        status="failed",
                        error=str(exc),
                    )
                    _xbot_print(f"处理错误: {exc}")
                manifest.scopes.append(result)
                manifest.total_fetched_rows += result.fetched_rows
                manifest.total_deleted_rows += result.deleted_rows
                manifest.total_inserted_rows += result.inserted_rows
                date_fetched_rows += result.fetched_rows
                date_deleted_rows += result.deleted_rows
                date_inserted_rows += result.inserted_rows
                if result.status != "success":
                    manifest.status = "failed"
                    _emit_step_event(
                        step_key=f"profit_loss_ingest_{target.strftime('%Y%m%d')}",
                        step_name=f"入库 {target.isoformat()}",
                        status="failed",
                        business_summary=f"{definition.table_comment} 在 {target.isoformat()} 入库失败。",
                        evidence={
                            "date": target.isoformat(),
                            "scope": scope_name,
                            "fetched_rows": result.fetched_rows,
                            "deleted_rows": result.deleted_rows,
                            "inserted_rows": result.inserted_rows,
                        },
                        error=result.error,
                    )
                    return manifest
                if poitype_index < len(config.poitypes) - 1 and config.scope_delay_seconds > 0:
                    _xbot_print("等待2秒后处理下一个渠道...")
                    time.sleep(config.scope_delay_seconds)
            _emit_step_event(
                step_key=f"profit_loss_ingest_{target.strftime('%Y%m%d')}",
                step_name=f"入库 {target.isoformat()}",
                status="success",
                business_summary=(
                    f"{target.isoformat()} 已完成，读取 {date_fetched_rows} 行，"
                    f"删除 {date_deleted_rows} 行，写入 {date_inserted_rows} 行。"
                ),
                evidence={
                    "date": target.isoformat(),
                    "fetched_rows": date_fetched_rows,
                    "deleted_rows": date_deleted_rows,
                    "inserted_rows": date_inserted_rows,
                },
            )
            if date_index < len(dates) - 1 and config.date_delay_seconds > 0:
                _xbot_print("等待3秒后处理下一天...")
                time.sleep(config.date_delay_seconds)

    manifest.status = "success"
    _emit_step_event(
        step_key="profit_loss_ingest_finish",
        step_name="完成入库",
        status="success",
        business_summary=(
            f"{definition.table_comment} 已完成，累计读取 {manifest.total_fetched_rows} 行，"
            f"删除 {manifest.total_deleted_rows} 行，写入 {manifest.total_inserted_rows} 行。"
        ),
        evidence={
            "date_start": dates[0].isoformat(),
            "date_end": dates[-1].isoformat(),
            "total_fetched_rows": manifest.total_fetched_rows,
            "total_deleted_rows": manifest.total_deleted_rows,
            "total_inserted_rows": manifest.total_inserted_rows,
        },
    )
    _xbot_print("所有数据处理完成！")
    return manifest


def _xbot_print(message: str) -> None:
    print(message, flush=True)


def _emit_step_event(
    *,
    step_key: str,
    step_name: str,
    status: str,
    business_summary: str,
    evidence: dict[str, Any] | None = None,
    error: str | None = None,
) -> None:
    payload: dict[str, Any] = {
        "step_key": step_key,
        "step_name": step_name,
        "status": status,
        "business_summary": business_summary,
        "evidence": evidence or {},
    }
    if error:
        payload["error"] = error
    print(f"SPANAI_STEP_EVENT: {json.dumps(payload, ensure_ascii=False)}", flush=True)


def manifest_path(output_root: Path, task_id: str, dates: list[str]) -> Path:
    if len(dates) == 1:
        folder = dates[0]
    else:
        folder = f"{dates[0]}_{dates[-1]}"
    return output_root / "profit-loss-ingest" / task_id / folder / "manifest.json"


def _headers() -> dict[str, str]:
    return {
        "Content-Type": "application/json;charset=UTF-8",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36 Edg/137.0.0.0"
        ),
    }


def _display_value(item: dict[str, Any], code: str) -> Any:
    return item.get(code, {}).get("indicValue", {}).get("displayValue", "")


def _row_from_item(
    definition: ProfitLossTaskDefinition,
    item: dict[str, Any],
    target_date: date,
    scope_poitype: str,
) -> tuple[Any, ...]:
    values: list[Any] = []
    for column in definition.columns:
        if column.name == "date":
            values.append(target_date)
        elif column.name == "store_name":
            values.append(_display_value(item, "poi_name"))
        elif column.name == "poitype":
            values.append(scope_poitype)
        elif column.display and column.source_code:
            values.append(_display_value(item, column.source_code))
        elif column.source_code:
            values.append(parse_value(item.get(column.source_code, {}).get("indicValue")))
        else:
            values.append(None)
    return tuple(values)


def _required_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is required for profit loss ingest.")
    return value


def _env_bool(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}
