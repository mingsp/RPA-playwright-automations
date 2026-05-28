import pytest


class FlakyGotoPage:
    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.goto_calls: list[tuple[str, str | None, int | None]] = []
        self.waits: list[int] = []

    def goto(self, url: str, wait_until: str | None = None, timeout: int | None = None) -> None:
        self.goto_calls.append((url, wait_until, timeout))
        if len(self.goto_calls) <= self.failures:
            raise RuntimeError(f"Page.goto: net::ERR_TIMED_OUT at {url}")

    def wait_for_timeout(self, milliseconds: int) -> None:
        self.waits.append(milliseconds)


def test_goto_with_retries_recovers_from_temporary_navigation_timeout():
    from finance_automation.ui import goto_with_retries

    page = FlakyGotoPage(failures=1)

    goto_with_retries(
        page,
        "https://example.com/bills",
        "测试平台",
        wait_until="domcontentloaded",
        timeout=120_000,
        attempts=3,
        retry_delay_ms=0,
    )

    assert page.goto_calls == [
        ("https://example.com/bills", "domcontentloaded", 120_000),
        ("https://example.com/bills", "domcontentloaded", 120_000),
    ]


def test_goto_with_retries_reports_all_attempts_when_navigation_keeps_failing():
    from finance_automation.ui import goto_with_retries

    page = FlakyGotoPage(failures=3)

    with pytest.raises(RuntimeError) as exc_info:
        goto_with_retries(
            page,
            "https://example.com/bills",
            "测试平台",
            wait_until="domcontentloaded",
            timeout=120_000,
            attempts=3,
            retry_delay_ms=0,
        )

    message = str(exc_info.value)
    assert "测试平台" in message
    assert "第 1 次" in message
    assert "第 2 次" in message
    assert "第 3 次" in message
    assert len(page.goto_calls) == 3
