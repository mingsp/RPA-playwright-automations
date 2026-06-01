from datetime import date

from finance_automation.platforms import taobao
from finance_automation.paths import DeliveryPaths
from finance_automation.platforms.taobao import (
    _click_ready_taobao_download,
    _select_all_store_and_city,
    _set_week_range,
    _settlement_frame,
    _taobao_export_payload_milliseconds,
    _validate_taobao_export_request_dates,
)


class FakeFrame:
    def __init__(self, url: str) -> None:
        self.url = url


class FakePage:
    def __init__(self) -> None:
        self.frames = [
            FakeFrame("https://example.com/other"),
            FakeFrame("https://ms.ele.me/app/tbsg-merchant/eb_settlement_bill/#/billV3"),
        ]

    def wait_for_timeout(self, _milliseconds: int) -> None:
        pass


def test_settlement_frame_prefers_taobao_bill_iframe():
    page = FakePage()

    frame = _settlement_frame(page, timeout_seconds=1)

    assert "eb_settlement_bill" in frame.url


class RecordingLocator:
    def __init__(self, frame: "RecordingFrame", selector: str) -> None:
        self.frame = frame
        self.selector = selector

    def click(self, timeout: int | None = None, force: bool | None = None) -> None:
        self.frame.clicked.append(self.selector)

    @property
    def first(self) -> "RecordingLocator":
        return self

    def wait_for(self, state: str | None = None, timeout: int | None = None) -> None:
        return None

    def is_visible(self) -> bool:
        return True

    def count(self) -> int:
        return 1

    def nth(self, index: int) -> "RecordingLocator":
        return self

    def all(self) -> list["RecordingLocator"]:
        return [self]

    def locator(self, selector: str) -> "RecordingLocator":
        return RecordingLocator(self.frame, f"{self.selector} {selector}")

    def get_by_text(self, text: str, exact: bool = False) -> "RecordingTextLocator":
        return RecordingTextLocator(self.frame)


class RecordingTextLocator:
    def __init__(self, frame: "RecordingFrame | None" = None) -> None:
        self.frame = frame

    @property
    def first(self) -> "RecordingTextLocator":
        return self

    def wait_for(self, state: str | None = None, timeout: int | None = None) -> None:
        return None

    def click(self, timeout: int | None = None, force: bool | None = None) -> None:
        if self.frame is not None:
            self.frame.clicked.append("text")

    def is_visible(self) -> bool:
        return True

    def all(self) -> list["RecordingTextLocator"]:
        return [self]


class TimeoutRecordingTextLocator(RecordingTextLocator):
    def __init__(self) -> None:
        super().__init__()
        self.timeout: int | None = None

    def wait_for(self, state: str | None = None, timeout: int | None = None) -> None:
        self.timeout = timeout
        if timeout is None or timeout <= 30_000:
            raise TimeoutError("Taobao bill form needs a longer render wait")


class RecordingFrame:
    def __init__(self) -> None:
        self.clicked: list[str] = []

    def get_by_text(self, _text: str, exact: bool = False) -> RecordingTextLocator:
        return RecordingTextLocator(self)

    def locator(self, selector: str) -> RecordingLocator:
        return RecordingLocator(self, selector)


class SlowBillFormFrame(RecordingFrame):
    def __init__(self) -> None:
        super().__init__()
        self.bill_time_locator = TimeoutRecordingTextLocator()

    def get_by_text(self, _text: str, exact: bool = False) -> RecordingTextLocator:
        return self.bill_time_locator


class DelayedDateFrame(RecordingFrame):
    def __init__(self) -> None:
        super().__init__()
        self.values = ["2026-05-21", "2026-05-27"]
        self.pending_start = False
        self.evaluate_calls = 0
        self.events: list[str] = []

    def locator(self, selector: str) -> RecordingLocator:
        frame = self

        class DelayedLocator(RecordingLocator):
            def click(self, timeout: int | None = None, force: bool | None = None) -> None:
                frame.clicked.append(selector)
                frame.events.append(selector)
                if 'td[title="2026-05-18"]' in selector:
                    frame.pending_start = True
                if 'td[title="2026-05-24"]' in selector:
                    frame.values[1] = "2026-05-24"

        return DelayedLocator(self, selector)

    def evaluate(self, _script: str, *args):
        if args:
            selector = str(args[0])
            if selector in {"开始日期", "结束日期"}:
                selector = f'input[placeholder="{selector}"]'
            self.clicked.append(selector)
            self.events.append(selector)
            if 'td[title="2026-05-18"]' in selector:
                self.pending_start = True
            if 'td[title="2026-05-24"]' in selector:
                self.values[1] = "2026-05-24"
            return True
        self.evaluate_calls += 1
        self.events.append(f"evaluate:{self.evaluate_calls}")
        if self.pending_start and self.evaluate_calls >= 2:
            self.values[0] = "2026-05-18"
        return list(self.values)


class RecordingShellPage:
    def __init__(self) -> None:
        self.waits: list[int] = []

    def wait_for_timeout(self, milliseconds: int) -> None:
        self.waits.append(milliseconds)


class StoreFilterFrame(RecordingFrame):
    def __init__(self) -> None:
        super().__init__()
        self.store_text = "全部"

    def evaluate(self, script: str, *args):
        if "ant-select-dropdown" in script:
            self.store_text = "全部"
            return True
        if "all" in script:
            return self.store_text
        return self.store_text


class ReadyExportRecordFrame(RecordingFrame):
    def __init__(self) -> None:
        super().__init__()
        self.download_clicked = False

    def evaluate(self, _script: str, *args):
        payload = args[0] if args else {}
        if payload.get("clickDownload"):
            self.download_clicked = True
            return "clicked"
        return "ready"


def test_taobao_week_range_uses_picker_cells_instead_of_direct_input_assignment(monkeypatch):
    frame = RecordingFrame()
    shell_page = RecordingShellPage()

    def fail_direct_assignment(*_args, **_kwargs):
        raise AssertionError("direct input assignment does not update Taobao export state")

    monkeypatch.setattr(taobao, "set_visible_input_values", fail_direct_assignment, raising=False)
    monkeypatch.setattr(taobao, "press_escape", lambda _page: None)

    _set_week_range(shell_page, frame, date(2026, 5, 18), date(2026, 5, 24))

    assert frame.clicked == [
        'input[placeholder="开始日期"]',
        '.ant-picker-dropdown td[title="2026-05-18"] .ant-picker-cell-inner',
        '.ant-picker-dropdown td[title="2026-05-24"] .ant-picker-cell-inner',
    ]


def test_taobao_week_range_waits_for_start_date_before_clicking_end(monkeypatch):
    frame = DelayedDateFrame()
    shell_page = RecordingShellPage()
    monkeypatch.setattr(taobao, "press_escape", lambda _page: None)

    _set_week_range(shell_page, frame, date(2026, 5, 18), date(2026, 5, 24))

    start_click_index = frame.events.index('.ant-picker-dropdown td[title="2026-05-18"] .ant-picker-cell-inner')
    end_click_index = frame.events.index('.ant-picker-dropdown td[title="2026-05-24"] .ant-picker-cell-inner')
    assert any(event.startswith("evaluate:") for event in frame.events[start_click_index:end_click_index])


def test_taobao_week_range_allows_slow_bill_form_render(monkeypatch):
    frame = SlowBillFormFrame()
    shell_page = RecordingShellPage()
    monkeypatch.setattr(taobao, "press_escape", lambda _page: None)

    _set_week_range(shell_page, frame, date(2026, 5, 18), date(2026, 5, 24))

    assert frame.bill_time_locator.timeout == 120_000


def test_taobao_store_filter_is_set_to_all_for_export(monkeypatch):
    frame = StoreFilterFrame()
    shell_page = RecordingShellPage()
    monkeypatch.setattr(taobao, "press_escape", lambda _page: None)

    _select_all_store_and_city(shell_page, frame)

    assert frame.store_text == "全部"


def test_taobao_export_record_status_can_be_checked_without_clicking_download():
    frame = ReadyExportRecordFrame()

    status = _click_ready_taobao_download(
        frame,
        "2026-05-18",
        "2026-05-24",
        click_download=False,
    )

    assert status == "ready"
    assert frame.download_clicked is False


def test_taobao_export_record_clicks_download_only_when_requested():
    frame = ReadyExportRecordFrame()

    status = _click_ready_taobao_download(frame, "2026-05-18", "2026-05-24")

    assert status == "clicked"
    assert frame.download_clicked is True


def test_taobao_export_request_date_guard_accepts_expected_week_range():
    post_data = "data=%7B%22beginDate%22%3A1779033600000%2C%22endDate%22%3A1779638399999%2C%22shopIdList%22%3Anull%2C%22shopCity%22%3A%22%22%7D"

    _validate_taobao_export_request_dates(post_data, date(2026, 5, 18), date(2026, 5, 24))

    assert _taobao_export_payload_milliseconds(post_data) == (1779033600000, 1779638399999)


def test_taobao_export_request_date_guard_rejects_wrong_single_day_range():
    post_data = "data=%7B%22beginDate%22%3A1777219200000%2C%22endDate%22%3A1777305599999%2C%22shopIdList%22%3Anull%2C%22shopCity%22%3A%22%22%7D"

    try:
        _validate_taobao_export_request_dates(post_data, date(2026, 5, 18), date(2026, 5, 24))
    except RuntimeError as exc:
        assert "date mismatch" in str(exc)
    else:
        raise AssertionError("Expected wrong Taobao export date range to be rejected")


class SubmitPage:
    def __init__(self) -> None:
        self.events: list[str] = []

    def goto(self, url: str, wait_until: str | None = None, timeout: int | None = None) -> None:
        self.events.append(f"goto:{url}")

    def wait_for_timeout(self, milliseconds: int) -> None:
        self.events.append(f"wait:{milliseconds}")

    def bring_to_front(self) -> None:
        self.events.append("front")


def test_taobao_submits_real_export_without_prechecking_existing_records(tmp_path, monkeypatch):
    page = SubmitPage()
    frame = RecordingFrame()
    paths = DeliveryPaths(tmp_path, date(2026, 5, 18), date(2026, 5, 24))
    paths.prepare()
    events: list[str] = []

    monkeypatch.setattr(taobao, "set_chrome_download_dir", lambda *_args: events.append("download-dir"))
    monkeypatch.setattr(taobao, "goto_with_retries", lambda *_args, **_kwargs: events.append("goto:taobao"))
    monkeypatch.setattr(taobao, "wait_for_manual_login", lambda *_args, **_kwargs: events.append("login-wait"))
    monkeypatch.setattr(taobao, "_settlement_frame", lambda *_args, **_kwargs: frame)
    monkeypatch.setattr(taobao, "_set_week_range", lambda *_args: events.append("date-range"))
    monkeypatch.setattr(taobao, "_select_all_store_and_city", lambda *_args: events.append("all-store"))
    monkeypatch.setattr(taobao, "_open_export_records", lambda _page: events.append("open-records"))
    monkeypatch.setattr(taobao, "_click_taobao_export_all_with_date_guard", lambda *_args: events.append("click:导出全部账单"))
    monkeypatch.setattr(
        taobao,
        "_inspect_existing_taobao_export",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("should not inspect existing records before submit")),
    )

    def click_button(_frame, label: str, timeout: int | None = None) -> None:
        events.append(f"click:{label}")

    monkeypatch.setattr(taobao, "click_button", click_button)

    task = taobao.submit_taobao_export(page, paths, date(2026, 5, 18), date(2026, 5, 24), 1800)

    assert task.platform == "taobao"
    assert events == [
        "download-dir",
        "goto:taobao",
        "login-wait",
        "date-range",
        "all-store",
        "click:搜索",
        "click:导出全部账单",
        "open-records",
    ]


def test_taobao_submits_new_export_only_after_no_existing_record(tmp_path, monkeypatch):
    page = SubmitPage()
    frame = RecordingFrame()
    paths = DeliveryPaths(tmp_path, date(2026, 5, 18), date(2026, 5, 24))
    paths.prepare()
    events: list[str] = []

    monkeypatch.setattr(taobao, "set_chrome_download_dir", lambda *_args: events.append("download-dir"))
    monkeypatch.setattr(taobao, "goto_with_retries", lambda *_args, **_kwargs: events.append("goto:taobao"))
    monkeypatch.setattr(taobao, "wait_for_manual_login", lambda *_args, **_kwargs: events.append("login-wait"))
    monkeypatch.setattr(taobao, "_settlement_frame", lambda *_args, **_kwargs: frame)
    monkeypatch.setattr(taobao, "_set_week_range", lambda *_args: events.append("date-range"))
    monkeypatch.setattr(taobao, "_select_all_store_and_city", lambda *_args: events.append("all-store"))
    monkeypatch.setattr(taobao, "_open_export_records", lambda _page: events.append("open-records"))
    monkeypatch.setattr(taobao, "_click_ready_taobao_download", lambda *_args, **_kwargs: "not_found")
    monkeypatch.setattr(taobao, "_refresh_taobao_export_records", lambda *_args: events.append("refresh-records"))
    monkeypatch.setattr(taobao, "_click_taobao_export_all_with_date_guard", lambda *_args: events.append("click:导出全部账单"))

    def click_button(_frame, label: str, timeout: int | None = None) -> None:
        events.append(f"click:{label}")

    monkeypatch.setattr(taobao, "click_button", click_button)

    task = taobao.submit_taobao_export(page, paths, date(2026, 5, 18), date(2026, 5, 24), 1800)

    assert task.platform == "taobao"
    assert events.index("goto:taobao") < events.index("open-records")
    assert events.count("click:搜索") == 1
    assert events.count("click:导出全部账单") == 1
