from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from finance_automation.tasks.cost_price_export.runner import (
    DingTalkConfig,
    build_cost_price_sql,
    calculate_cost_price_window,
    config_from_file,
    cost_price_output_path,
    send_dingtalk_file,
    write_cost_price_workbook,
)


def test_calculate_cost_price_window_uses_run_date_minus_two_days():
    window = calculate_cost_price_window(date(2026, 6, 3))

    assert window.run_date == date(2026, 6, 3)
    assert window.month_start == date(2026, 6, 1)
    assert window.cutoff_date == date(2026, 6, 1)


def test_calculate_cost_price_window_crosses_previous_month():
    window = calculate_cost_price_window(date(2026, 6, 1))

    assert window.month_start == date(2026, 5, 1)
    assert window.cutoff_date == date(2026, 5, 30)


def test_build_cost_price_sql_preserves_business_filters():
    sql = build_cost_price_sql()

    assert "profit_loss_analysis_all_channel" in sql
    assert "GROUP BY store_name" in sql
    assert "SUM(order_cnt)" in sql
    assert "SUM(payout_amt)" in sql
    assert "SUM(prod_cost_amt_1)" in sql


def test_config_from_file_loads_task_config(tmp_path):
    config_path = tmp_path / "config.local.json"
    config_path.write_text(
        """{
  "output_root": "configured-output",
  "database": {
    "host": "db-host",
    "port": 3307,
    "user": "db-user",
    "password": "db-password",
    "database": "db-name",
    "charset": "utf8mb4"
  },
  "delivery": {
    "enabled": true,
    "route_id": "finance-cost-price-dingtalk",
    "dingtalk": {
      "app_key": "app-key",
      "app_secret": "app-secret",
      "robot_code": "robot-code",
      "open_conversation_id": "conversation-id"
    }
  }
}""",
        encoding="utf-8",
    )

    config = config_from_file(config_path, run_date=date(2026, 6, 3))

    assert config.output_root == Path("configured-output")
    assert config.db.host == "db-host"
    assert config.db.port == 3307
    assert config.delivery_enabled is True
    assert config.delivery_route_id == "finance-cost-price-dingtalk"
    assert config.dingtalk is not None
    assert config.dingtalk.robot_code == "robot-code"


def test_config_from_file_can_disable_delivery_even_when_file_enables_it(tmp_path):
    config_path = tmp_path / "config.local.json"
    config_path.write_text(
        """{
  "database": {
    "host": "db-host",
    "user": "db-user",
    "password": "db-password",
    "database": "db-name"
  },
  "delivery": {
    "enabled": true,
    "route_id": "finance-cost-price-dingtalk",
    "dingtalk": {
      "app_key": "app-key",
      "app_secret": "app-secret",
      "robot_code": "robot-code",
      "open_conversation_id": "conversation-id"
    }
  }
}""",
        encoding="utf-8",
    )

    config = config_from_file(config_path, delivery_enabled=False)

    assert config.delivery_enabled is False
    assert config.dingtalk is None


def test_write_cost_price_workbook(tmp_path):
    df = pd.DataFrame(
        [
            {
                "门店名称": "测试门店",
                "订单量": 3,
                "总费用": 18.5,
                "三方配送费": 2.5,
                "配送服务费": 1.5,
                "佣金": 0.8,
                "商品成本": 12.0,
            },
        ]
    )
    window = calculate_cost_price_window(date(2026, 6, 3))
    output = cost_price_output_path(tmp_path, window)

    write_cost_price_workbook(df, output)

    assert output.exists()
    workbook = load_workbook(output)
    assert workbook.sheetnames == ["成本数据"]
    sheet = workbook["成本数据"]
    assert [cell.value for cell in sheet[1]] == ["门店名称", "订单量", "总费用", "三方配送费", "配送服务费", "佣金", "商品成本"]
    assert [cell.value for cell in sheet[2]] == ["测试门店", 3, 18.5, 2.5, 1.5, 0.8, 12.0]


def test_send_dingtalk_file_uses_generated_file_path(tmp_path, monkeypatch):
    sent = []
    file_path = tmp_path / "美团成本数据_2026-06-03.xlsx"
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
            assert uploaded[0] == "spanai-finance-export.xlsx"
            assert uploaded[1].name == str(file_path)
            return FakeResponse({"media_id": "media-id"})
        return FakeResponse({"processQueryKey": "query-key"})

    monkeypatch.setattr("finance_automation.tasks.cost_price_export.runner.requests.get", fake_get)
    monkeypatch.setattr("finance_automation.tasks.cost_price_export.runner.requests.post", fake_post)

    response = send_dingtalk_file(config, file_path)

    assert response == {"processQueryKey": "query-key"}
    assert sent[0][0] == "get"
    assert sent[1][0] == "post"
    assert sent[2][0] == "post"
    assert sent[2][1] == "https://api.dingtalk.com/v1.0/robot/groupMessages/send"
    body = sent[2][2]["data"].decode("utf-8")
    assert "robot-code" in body
    assert "conversation-id" in body
    assert "media-id" in body
    payload = json.loads(body)
    msg_param = json.loads(payload["msgParam"])
    assert msg_param["fileName"] == file_path.name


def test_send_dingtalk_file_raises_when_robot_response_fails(tmp_path, monkeypatch):
    file_path = tmp_path / "美团成本数据_2026-06-03.xlsx"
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
        return FakeResponse({"access_token": "token"})

    def fake_post(url, **kwargs):
        if "media/upload" in url:
            return FakeResponse({"media_id": "media-id"})
        return FakeResponse({"code": "resource.not.found", "message": "robot not found"})

    monkeypatch.setattr("finance_automation.tasks.cost_price_export.runner.requests.get", fake_get)
    monkeypatch.setattr("finance_automation.tasks.cost_price_export.runner.requests.post", fake_post)

    try:
        send_dingtalk_file(config, file_path)
    except RuntimeError as exc:
        assert "send robot file failed" in str(exc)
    else:
        raise AssertionError("Expected robot delivery failure to raise RuntimeError.")
