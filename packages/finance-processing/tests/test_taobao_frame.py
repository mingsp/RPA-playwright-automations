from datetime import date

from finance_automation.platforms import taobao
from finance_automation.platforms.taobao import _select_all_store_and_city, _set_week_range, _settlement_frame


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


class RecordingFrame:
    def __init__(self) -> None:
        self.clicked: list[str] = []

    def get_by_text(self, _text: str, exact: bool = False) -> RecordingTextLocator:
        return RecordingTextLocator(self)

    def locator(self, selector: str) -> RecordingLocator:
        return RecordingLocator(self, selector)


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
    assert "evaluate:2" in frame.events[start_click_index:end_click_index]


def test_taobao_store_filter_is_set_to_all_for_export(monkeypatch):
    frame = StoreFilterFrame()
    shell_page = RecordingShellPage()
    monkeypatch.setattr(taobao, "press_escape", lambda _page: None)

    _select_all_store_and_city(shell_page, frame)

    assert frame.store_text == "全部"
