from __future__ import annotations

from datetime import date

import pandas as pd
from openpyxl import load_workbook

from finance_automation.tasks.delivery_fee_export.runner import (
    DingTalkConfig,
    build_delivery_fee_sql,
    calculate_delivery_fee_window,
    delivery_fee_output_path,
    send_dingtalk_file,
    write_delivery_fee_workbook,
)


def test_calculate_delivery_fee_window_uses_run_date_minus_two_days():
    window = calculate_delivery_fee_window(date(2026, 6, 3))

    assert window.run_date == date(2026, 6, 3)
    assert window.month_start == date(2026, 6, 1)
    assert window.cutoff_date == date(2026, 6, 1)


def test_calculate_delivery_fee_window_crosses_previous_month():
    window = calculate_delivery_fee_window(date(2026, 6, 1))

    assert window.month_start == date(2026, 5, 1)
    assert window.cutoff_date == date(2026, 5, 30)


def test_build_delivery_fee_sql_preserves_business_filters():
    sql = build_delivery_fee_sql()

    assert "delivery_analysis_data" in sql
    assert "channel = '全渠道'" in sql
    assert "GROUP BY store_name" in sql
    assert "SUM(dlvy_ord_cnt_current)" in sql
    assert "SUM(poi_shipping_base_fee_current)" in sql


def test_write_delivery_fee_workbook(tmp_path):
    df = pd.DataFrame(
        [
            {"门店名称": "测试门店", "配送订单数": 3, "基础配送费": 12.5},
        ]
    )
    window = calculate_delivery_fee_window(date(2026, 6, 3))
    output = delivery_fee_output_path(tmp_path, window)

    write_delivery_fee_workbook(df, output)

    assert output.exists()
    workbook = load_workbook(output)
    assert workbook.sheetnames == ["配送数据"]
    sheet = workbook["配送数据"]
    assert [cell.value for cell in sheet[1]] == ["门店名称", "配送订单数", "基础配送费"]
    assert [cell.value for cell in sheet[2]] == ["测试门店", 3, 12.5]


def test_send_dingtalk_file_uses_generated_file_path(tmp_path, monkeypatch):
    sent = []
    file_path = tmp_path / "美团配送数据_2026-06-03.xlsx"
    file_path.write_bytes(b"fake")
    config = DingTalkConfig(
        app_key="app-key",
        app_secret="app-secret",
        robot_code="robot-code",
        open_conversation_id="conversation-id",
    )

    class FakeResponse:
        def __init__(self, payload):
            self._payload = payload

        def json(self):
            return self._payload

    def fake_get(url, params, timeout):
        sent.append(("get", url, params, timeout))
        return FakeResponse({"access_token": "token"})

    def fake_post(url, **kwargs):
        sent.append(("post", url, kwargs))
        if "media/upload" in url:
            uploaded = kwargs["files"]["media"]
            assert uploaded.name == str(file_path)
            return FakeResponse({"media_id": "media-id"})
        return FakeResponse({"ok": True})

    monkeypatch.setattr("finance_automation.tasks.delivery_fee_export.runner.requests.get", fake_get)
    monkeypatch.setattr("finance_automation.tasks.delivery_fee_export.runner.requests.post", fake_post)

    response = send_dingtalk_file(config, file_path)

    assert response == {"ok": True}
    assert sent[0][0] == "get"
    assert sent[1][0] == "post"
    assert sent[2][0] == "post"
