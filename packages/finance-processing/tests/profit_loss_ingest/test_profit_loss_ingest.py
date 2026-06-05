from __future__ import annotations

from datetime import date
from pathlib import Path

from finance_automation.tasks.profit_loss_all_channel_ingest.definition import ALL_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_by_channel_ingest.definition import BY_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_ingest_common import (
    DEFAULT_PROFIT_LOSS_DAYS,
    DatabaseConfig,
    IngestRunConfig,
    QnhApiConfig,
    build_create_table_sql,
    build_insert_sql,
    calculate_date_range,
    config_from_file,
    extract_qnh_et,
    parse_value,
    validate_profit_loss_window,
)
from finance_automation.tasks import profit_loss_ingest_common as common


def test_calculate_date_range_defaults_to_t2_backwards():
    dates = calculate_date_range(run_date=date(2026, 6, 3), days=3)

    assert dates == [date(2026, 5, 30), date(2026, 5, 31), date(2026, 6, 1)]


def test_calculate_date_range_defaults_to_xbot_33_day_window():
    dates = calculate_date_range(run_date=date(2026, 6, 5))

    assert len(dates) == DEFAULT_PROFIT_LOSS_DAYS
    assert dates[0] == date(2026, 5, 2)
    assert dates[-1] == date(2026, 6, 3)


def test_calculate_date_range_accepts_single_target_date():
    dates = calculate_date_range(run_date=date(2026, 6, 3), days=33, target_date=date(2026, 6, 1))

    assert dates == [date(2026, 6, 1)]


def test_validate_profit_loss_window_rejects_accidental_short_window():
    config = IngestRunConfig(
        db=DatabaseConfig(host="db", user="user", password="password", database="finance"),
        api=QnhApiConfig(et="et", mtgsig_url="http://mtgsig"),
        output_root=Path("outputs"),
        run_date=date(2026, 6, 4),
        days=1,
    )

    try:
        validate_profit_loss_window(config)
    except ValueError as exc:
        assert "rolling 33-day window" in str(exc)
    else:
        raise AssertionError("Expected short profit loss window to be rejected.")


def test_validate_profit_loss_window_rejects_too_fast_standard_window():
    config = IngestRunConfig(
        db=DatabaseConfig(host="db", user="user", password="password", database="finance"),
        api=QnhApiConfig(et="et", mtgsig_url="http://mtgsig"),
        output_root=Path("outputs"),
        run_date=date(2026, 6, 4),
        days=33,
        date_delay_seconds=0.2,
    )

    try:
        validate_profit_loss_window(config)
    except ValueError as exc:
        assert "at least 3 seconds between dates" in str(exc)
    else:
        raise AssertionError("Expected too-fast standard profit loss window to be rejected.")


def test_validate_profit_loss_window_allows_explicit_single_date_repair():
    config = IngestRunConfig(
        db=DatabaseConfig(host="db", user="user", password="password", database="finance"),
        api=QnhApiConfig(et="et", mtgsig_url="http://mtgsig"),
        output_root=Path("outputs"),
        run_date=date(2026, 6, 4),
        days=1,
        target_date=date(2026, 6, 2),
    )

    validate_profit_loss_window(config)


def test_parse_value_prefers_origin_value():
    assert parse_value({"originValue": "12.30", "displayValue": "12.30元"}) == "12.30"
    assert parse_value(3) == 3
    assert parse_value(None) is None


def test_extract_qnh_et_supports_cookie_store_payload_text():
    assert extract_qnh_et('{"_et": "abc123"}') == "abc123"
    assert extract_qnh_et("_et=abc123; other=value") == "abc123"
    assert extract_qnh_et('{"cookie": "missing"}') is None


def test_by_channel_definition_preserves_gold_standard_shape():
    sql = build_create_table_sql(BY_CHANNEL_DEFINITION)

    assert "profit_loss_analysis_by_channel" in sql
    assert "financial_analysis_poi_tab_channel_table_new_v1" not in sql
    assert "UNIQUE KEY `uniq_scope` (`store_name`, `channel_name`, `date`)" in sql
    assert "channel_name" in BY_CHANNEL_DEFINITION.selected_data_codes
    assert "ord_net_profit_online" in BY_CHANNEL_DEFINITION.selected_data_codes
    assert "ord_net_profit_online.1" in build_insert_sql(BY_CHANNEL_DEFINITION)


def test_all_channel_definition_preserves_gold_standard_shape():
    sql = build_create_table_sql(ALL_CHANNEL_DEFINITION)

    assert "profit_loss_analysis_all_channel" in sql
    assert "UNIQUE KEY `uniq_scope` (`store_name`, `date`)" in sql
    assert "cdf__income__1" in ALL_CHANNEL_DEFINITION.selected_data_codes
    assert "cdf__payout__6" in ALL_CHANNEL_DEFINITION.selected_data_codes
    assert "stock_adj_sub_amt" in build_insert_sql(ALL_CHANNEL_DEFINITION)


def test_row_mapping_by_channel_uses_display_channel_and_origin_values():
    item = {
        "poi_name": {"indicValue": {"displayValue": "测试门店"}},
        "channel_name": {"indicValue": {"displayValue": "美团"}},
        "settlement_amt": {"indicValue": {"originValue": "100.25"}},
        "order_cnt": {"indicValue": {"originValue": 5}},
        "ord_net_profit_online": {"indicValue": {"originValue": "8.5"}},
    }

    row = common._row_from_item(BY_CHANNEL_DEFINITION, item, date(2026, 6, 2), "总部")
    values = dict(zip([column.name for column in BY_CHANNEL_DEFINITION.columns], row))

    assert values["date"] == date(2026, 6, 2)
    assert values["store_name"] == "测试门店"
    assert values["poitype"] == "总部"
    assert values["channel_name"] == "美团"
    assert values["settlement_amt"] == "100.25"
    assert values["order_cnt"] == 5
    assert values["ord_net_profit_online.1"] == "8.5"


def test_row_mapping_all_channel_maps_custom_income_and_payout_codes():
    item = {
        "poi_name": {"indicValue": {"displayValue": "测试门店"}},
        "cdf__income__1": {"indicValue": {"originValue": "10"}},
        "cdf__income__999": {"indicValue": {"originValue": "2"}},
        "cdf__payout__6": {"indicValue": {"originValue": "1.5"}},
    }

    row = common._row_from_item(ALL_CHANNEL_DEFINITION, item, date(2026, 6, 2), "加盟商")
    values = dict(zip([column.name for column in ALL_CHANNEL_DEFINITION.columns], row))

    assert values["store_name"] == "测试门店"
    assert values["poitype"] == "加盟商"
    assert values["offline_sales_income"] == "10"
    assert values["other_income"] == "2"
    assert values["office_supplies"] == "1.5"


def test_config_from_file_loads_test_database_config(tmp_path):
    config_path = tmp_path / "config.local.json"
    config_path.write_text(
        """{
  "output_root": "outputs",
  "database": {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "test-user",
    "password": "test-password",
    "database": "spanai_qnh_test",
    "charset": "utf8mb4"
  },
  "qnh_api": {
    "et": "test-et",
    "mtgsig_url": "http://127.0.0.1:5000/mtgsig",
    "request_delay_seconds": 0,
    "page_size": 10,
    "timeout_seconds": 5
  },
  "run": {
    "days": 1,
    "poitypes": [0],
    "retention_months": 6,
    "scope_delay_seconds": 0,
    "date_delay_seconds": 0
  }
}""",
        encoding="utf-8",
    )

    config = config_from_file(config_path, target_date=date(2026, 6, 2))

    assert config.db.database == "spanai_qnh_test"
    assert config.api.et == "test-et"
    assert config.api.page_size == 10
    assert config.target_date == date(2026, 6, 2)
    assert config.poitypes == (0,)


def test_run_profit_loss_ingest_emits_xbot_gold_standard_prints(monkeypatch, tmp_path, capsys):
    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

    monkeypatch.setattr(common, "get_db_connection", lambda _config: FakeConnection())
    monkeypatch.setattr(
        common,
        "create_table_if_needed",
        lambda _conn, definition: common._xbot_print(f"表 {definition.table_name} 创建或检查完成"),
    )
    monkeypatch.setattr(
        common,
        "delete_old_data",
        lambda _conn, _table_name, _months: common._xbot_print("已删除 0 条 2025-12-01 之前的旧数据") or 0,
    )
    monkeypatch.setattr(common, "get_poi_ids", lambda _api: [1001, 1002])
    monkeypatch.setattr(
        common,
        "fetch_profit_loss_rows",
        lambda _api, _definition, _poi_ids, target, _poitype_id: [
            (target, "测试门店", "总部"),
        ],
    )

    def fake_replace(_conn, _definition, target, scope_name, rows):
        common._xbot_print(f"已删除 0 条 {target.strftime('%Y%m%d')} 门店类别 {scope_name} 的现有数据")
        common._xbot_print(f"成功插入 {len(rows)} 条数据")
        return common.ScopeResult(
            date=target.isoformat(),
            poitype=scope_name,
            fetched_rows=len(rows),
            deleted_rows=0,
            inserted_rows=len(rows),
        )

    monkeypatch.setattr(common, "replace_scope_data", fake_replace)

    config = IngestRunConfig(
        db=DatabaseConfig(host="db", user="user", password="password", database="finance"),
        api=QnhApiConfig(et="et", mtgsig_url="http://mtgsig"),
        output_root=tmp_path,
        target_date=date(2026, 6, 2),
        poitypes=(0,),
        scope_delay_seconds=0,
        date_delay_seconds=0,
    )

    manifest = common.run_profit_loss_ingest(config, ALL_CHANNEL_DEFINITION)
    output = capsys.readouterr().out

    assert manifest.status == "success"
    assert "将处理以下日期（从远到近）: ['20260602']" in output
    assert "将处理以下门店类别: ['总部']" in output
    assert "开始获取门店列表..." in output
    assert "获取到 2 个门店" in output
    assert "正在处理第 1/1 天: 20260602" in output
    assert "--- 处理类别 总部 (1/1) ---" in output
    assert "类别 总部 共获取到 1 条有效数据，开始写入数据库..." in output
    assert "已删除 0 条 20260602 门店类别 总部 的现有数据" in output
    assert "成功插入 1 条数据" in output
    assert "所有数据处理完成！" in output


def test_fetch_rows_raises_when_api_returns_error(monkeypatch):
    def fake_get_mtgsig(api, method, url, params, data):
        return "sig"

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"code": 1, "message": "failed"}

    monkeypatch.setattr(common, "get_mtgsig", fake_get_mtgsig)
    monkeypatch.setattr(common.requests, "post", lambda *args, **kwargs: FakeResponse())

    try:
        common.fetch_profit_loss_rows(
            common.QnhApiConfig(et="et", mtgsig_url="http://mtgsig"),
            BY_CHANNEL_DEFINITION,
            [1],
            date(2026, 6, 2),
            0,
        )
    except RuntimeError as exc:
        assert "QNH profit loss API failed" in str(exc)
    else:
        raise AssertionError("Expected API failure to raise RuntimeError.")
