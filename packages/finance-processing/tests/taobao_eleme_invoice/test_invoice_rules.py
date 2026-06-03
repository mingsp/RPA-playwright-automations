from datetime import date
import os

import pytest

from scripts.run_taobao_eleme_invoice import load_env_file

from finance_automation.tasks.taobao_eleme_invoice.runner import (
    BAOJI_INVOICE_TITLES,
    EMAIL_BAOJI_ENV,
    EMAIL_DEFAULT_ENV,
    InvoiceAccountConfig,
    InvoiceEmailConfig,
    InvoiceProject,
    InvoiceRunConfig,
    choose_invoice_email,
    invoice_title_names_from_payloads,
    invoice_projects,
    parse_invoice_title_names,
    previous_invoice_month,
    run_invoice,
)


def test_previous_invoice_month_uses_last_calendar_month_for_mid_month_run():
    assert previous_invoice_month(date(2026, 6, 15)) == (2026, 5)


def test_previous_invoice_month_rolls_back_year_for_january_run():
    assert previous_invoice_month(date(2026, 1, 15)) == (2025, 12)


def test_parse_invoice_title_names_preserves_xbot_record_order():
    payload = {
        "data": {
            "recordList": [
                {"titleName": "A 公司"},
                {"titleName": "B 公司"},
                {"titleName": "A 公司"},
            ]
        }
    }

    assert parse_invoice_title_names(payload) == ["A 公司", "B 公司", "A 公司"]


def test_parse_invoice_title_names_treats_missing_record_list_as_empty():
    assert parse_invoice_title_names({"data": {"recordList": None}}) == []


def test_invoice_title_names_from_payloads_ignores_prefetch_none_response():
    payloads = [
        {"data": {"recordList": None}},
        {"data": {"recordList": [{"titleName": "A 公司"}, {"titleName": "B 公司"}]}},
    ]

    assert invoice_title_names_from_payloads(payloads) == (["A 公司", "B 公司"], True)


def test_invoice_title_names_from_payloads_deduplicates_repeated_responses():
    payloads = [
        {"data": {"recordList": [{"titleName": "A 公司"}, {"titleName": "B 公司"}]}},
        {"data": {"recordList": [{"titleName": "A 公司"}, {"titleName": "C 公司"}]}},
    ]

    assert invoice_title_names_from_payloads(payloads) == (["A 公司", "B 公司", "C 公司"], True)


def test_invoice_title_names_from_payloads_reports_seen_empty_list():
    assert invoice_title_names_from_payloads([{"data": {"recordList": []}}]) == ([], True)


def test_invoice_title_names_from_payloads_accepts_nested_data_list_shape():
    payloads = [{"data": {"data": [{"titleName": "A 公司"}, {"name": "ignored"}]}}]

    assert invoice_title_names_from_payloads(payloads) == (["A 公司"], True)


def test_invoice_title_names_from_payloads_reports_missing_list():
    assert invoice_title_names_from_payloads([{"data": {"recordList": None}}]) == ([], False)


def test_choose_invoice_email_routes_two_baoji_titles_to_baoji_mailbox():
    config = InvoiceEmailConfig(default_email="default@example.test", baoji_email="baoji@example.test")

    for title in BAOJI_INVOICE_TITLES:
        assert choose_invoice_email(title, config) == "baoji@example.test"


def test_choose_invoice_email_routes_other_titles_to_default_mailbox():
    config = InvoiceEmailConfig(default_email="default@example.test", baoji_email="baoji@example.test")

    assert choose_invoice_email("西安正能惠众商业运营管理有限公司", config) == "default@example.test"


def test_email_config_requires_both_mailboxes(monkeypatch):
    monkeypatch.delenv(EMAIL_DEFAULT_ENV, raising=False)
    monkeypatch.setenv(EMAIL_BAOJI_ENV, "baoji@example.test")

    with pytest.raises(RuntimeError, match=EMAIL_DEFAULT_ENV):
        InvoiceEmailConfig.from_env()


def test_load_env_file_sets_missing_values_without_overriding_existing(tmp_path, monkeypatch):
    monkeypatch.setenv("EXISTING_VALUE", "from-process")
    env_file = tmp_path / "invoice.env"
    env_file.write_text(
        "\n".join(
            [
                "# local secrets",
                "NEW_VALUE='from file'",
                'EXISTING_VALUE="from file"',
            ]
        ),
        encoding="utf-8",
    )

    load_env_file(env_file)

    assert os.environ["NEW_VALUE"] == "from file"
    assert os.environ["EXISTING_VALUE"] == "from-process"


def test_invoice_projects_follow_xbot_main_flow_order():
    assert invoice_projects() == (
        InvoiceProject("技术服务费", "去开票", requires_invoice_rule_agreement=False),
        InvoiceProject(
            "店铺推广费",
            "店铺推广费",
            requires_invoice_rule_agreement=True,
            repeat_entry_for_each_title=True,
        ),
        InvoiceProject(
            "呼单增值服务",
            "呼单/增值服务",
            requires_invoice_rule_agreement=False,
            repeat_entry_for_each_title=True,
        ),
    )


def test_run_invoice_processes_projects_in_xbot_order_and_restores_account(tmp_path):
    events: list[tuple] = []

    class FakeAutomation:
        def switch_to_total_account(self, account):
            events.append(("switch-total", account.username))

        def process_project(self, project, target_year, target_month, email_config):
            events.append(("project", project.name, target_year, target_month))
            return []

        def restore_personal_account(self, account):
            events.append(("restore", account.username))

    config = InvoiceRunConfig(
        output_dir=tmp_path,
        run_date=date(2026, 6, 15),
        email=InvoiceEmailConfig(default_email="default@example.test", baoji_email="baoji@example.test"),
        total_account=InvoiceAccountConfig(username="total", password="secret"),
        restore_account=InvoiceAccountConfig(username="personal", password="secret"),
        auto_launch_browser=False,
        login_mode="auto",
    )

    manifest = run_invoice(config, automation=FakeAutomation())

    assert manifest.status == "success"
    assert events == [
        ("switch-total", "total"),
        ("project", "技术服务费", 2026, 5),
        ("project", "店铺推广费", 2026, 5),
        ("project", "呼单增值服务", 2026, 5),
        ("restore", "personal"),
    ]
    assert manifest.account_restore_status == "success"


def test_run_invoice_manual_login_mode_does_not_touch_login_or_restore(tmp_path):
    events: list[tuple] = []

    class FakeAutomation:
        def prepare_invoice_service(self):
            events.append(("prepare",))

        def switch_to_total_account(self, account):
            events.append(("switch-total", account.username))

        def process_project(self, project, target_year, target_month, email_config):
            events.append(("project", project.name, target_year, target_month))
            return []

        def restore_personal_account(self, account):
            events.append(("restore", account.username))

    config = InvoiceRunConfig(
        output_dir=tmp_path,
        run_date=date(2026, 6, 15),
        email=InvoiceEmailConfig(default_email="default@example.test", baoji_email="baoji@example.test"),
        auto_launch_browser=False,
    )

    manifest = run_invoice(config, automation=FakeAutomation())

    assert manifest.status == "success"
    assert events == [
        ("prepare",),
        ("project", "技术服务费", 2026, 5),
        ("project", "店铺推广费", 2026, 5),
        ("project", "呼单增值服务", 2026, 5),
    ]
    assert manifest.account_restore_status == "skipped_manual_login_mode"


def test_run_invoice_restores_personal_account_after_all_projects_are_attempted(tmp_path):
    events: list[str] = []

    class FakeAutomation:
        def switch_to_total_account(self, _account):
            events.append("switch-total")

        def process_project(self, project, _target_year, _target_month, _email_config):
            events.append(f"project:{project.name}")
            raise RuntimeError("amount page timeout")

        def restore_personal_account(self, _account):
            events.append("restore")

    config = InvoiceRunConfig(
        output_dir=tmp_path,
        run_date=date(2026, 6, 15),
        email=InvoiceEmailConfig(default_email="default@example.test", baoji_email="baoji@example.test"),
        total_account=InvoiceAccountConfig(username="total", password="secret"),
        restore_account=InvoiceAccountConfig(username="personal", password="secret"),
        auto_launch_browser=False,
        login_mode="auto",
    )

    manifest = run_invoice(config, automation=FakeAutomation())

    assert manifest.status == "failed"
    assert manifest.account_restore_status == "success"
    assert events == [
        "switch-total",
        "project:技术服务费",
        "project:店铺推广费",
        "project:呼单增值服务",
        "restore",
    ]
    assert [project.project for project in manifest.projects] == ["技术服务费", "店铺推广费", "呼单增值服务"]
    assert all(project.status == "failed" for project in manifest.projects)
    assert all("amount page timeout" in (project.error or "") for project in manifest.projects)


def test_run_invoice_does_not_restore_when_total_account_switch_fails(tmp_path):
    events: list[str] = []

    class FakeAutomation:
        def switch_to_total_account(self, _account):
            events.append("switch-total")
            raise RuntimeError("login verification required")

        def process_project(self, project, _target_year, _target_month, _email_config):
            events.append(f"project:{project.name}")
            return []

        def restore_personal_account(self, _account):
            events.append("restore")

    config = InvoiceRunConfig(
        output_dir=tmp_path,
        run_date=date(2026, 6, 15),
        email=InvoiceEmailConfig(default_email="default@example.test", baoji_email="baoji@example.test"),
        total_account=InvoiceAccountConfig(username="total", password="secret"),
        restore_account=InvoiceAccountConfig(username="personal", password="secret"),
        auto_launch_browser=False,
        login_mode="auto",
    )

    manifest = run_invoice(config, automation=FakeAutomation())

    assert manifest.status == "failed"
    assert manifest.account_restore_status == "skipped_account_switch_failed"
    assert events == ["switch-total"]
    assert manifest.projects[0].project == "account-switch"
    assert "login verification required" in manifest.projects[0].error
