from datetime import date
from pathlib import Path

from finance_automation.dates import last_complete_week, parse_week_start
from finance_automation.platforms.models import ExportedFile, PendingExport
from finance_automation.runner import RunConfig, run_exports


def test_last_complete_week_returns_previous_monday_to_sunday_for_a_monday():
    start, end = last_complete_week(date(2026, 5, 25))

    assert start == date(2026, 5, 18)
    assert end == date(2026, 5, 24)


def test_last_complete_week_returns_same_previous_week_for_midweek():
    start, end = last_complete_week(date(2026, 5, 27))

    assert start == date(2026, 5, 18)
    assert end == date(2026, 5, 24)


def test_last_complete_week_returns_previous_week_for_next_monday():
    start, end = last_complete_week(date(2026, 6, 1))

    assert start == date(2026, 5, 25)
    assert end == date(2026, 5, 31)


def test_parse_week_start_requires_monday():
    assert parse_week_start("2026-05-18") == date(2026, 5, 18)

    try:
        parse_week_start("2026-05-19")
    except ValueError as exc:
        assert "must be a Monday" in str(exc)
    else:
        raise AssertionError("Expected non-Monday week start to fail")


def test_run_exports_writes_failed_manifest_when_cdp_connection_fails(tmp_path, monkeypatch):
    monkeypatch.setattr("finance_automation.runner.ensure_cdp_browser", lambda *_args, **_kwargs: None)

    class FakeChromium:
        def connect_over_cdp(self, _endpoint):
            raise RuntimeError("connect ECONNREFUSED 127.0.0.1:9224")

    class FakePlaywright:
        chromium = FakeChromium()

    class FakeSyncPlaywright:
        def __enter__(self):
            return FakePlaywright()

        def __exit__(self, *_args):
            return False

    monkeypatch.setattr("finance_automation.runner.sync_playwright", lambda: FakeSyncPlaywright())

    manifest = run_exports(
        RunConfig(
            cdp_endpoint="http://127.0.0.1:9224",
            output_dir=tmp_path,
            week_start=date(2026, 5, 18),
        )
    )

    assert manifest.status == "failed"
    assert manifest.platforms[0].platform == "browser"
    assert "ECONNREFUSED" in manifest.platforms[0].error
    assert (tmp_path / "exports" / "2026-05-18_2026-05-24" / "manifest.json").exists()


def test_run_exports_submits_all_platforms_before_collecting(tmp_path, monkeypatch):
    events: list[str] = []

    class FakePage:
        def __init__(self, name: str):
            self.name = name
            self.closed = False

        def is_closed(self):
            return self.closed

        def close(self):
            self.closed = True
            events.append(f"close:{self.name}")

    class FakeContext:
        def __init__(self):
            self.pages = []

        def new_page(self):
            page = FakePage(f"page-{len(self.pages) + 1}")
            self.pages.append(page)
            return page

    class FakeBrowser:
        def __init__(self):
            self.contexts = [FakeContext()]

        def close(self):
            events.append("browser:close")

    class FakeChromium:
        def connect_over_cdp(self, _endpoint):
            return FakeBrowser()

    class FakePlaywright:
        chromium = FakeChromium()

    class FakeSyncPlaywright:
        def __enter__(self):
            return FakePlaywright()

        def __exit__(self, *_args):
            return False

    def submitter(platform: str):
        def _submit(page, paths, _start, _end, _timeout_seconds):
            events.append(f"submit:{platform}")

            def _collect():
                events.append(f"collect:{platform}")
                raw = tmp_path / f"{platform}-raw.xlsx"
                final = tmp_path / f"{platform}-final.xlsx"
                raw.write_bytes(b"raw")
                final.write_bytes(b"final")
                return ExportedFile(platform, raw, final)

            return PendingExport(platform=platform, page=page, collect=_collect)

        return _submit

    monkeypatch.setattr("finance_automation.runner.sync_playwright", lambda: FakeSyncPlaywright())
    monkeypatch.setattr("finance_automation.runner.ensure_cdp_browser", lambda *_args, **_kwargs: events.append("ensure:browser"))
    monkeypatch.setattr(
        "finance_automation.runner.PLATFORM_SUBMITTERS",
        {
            "taobao": submitter("taobao"),
            "jd": submitter("jd"),
            "douyin": submitter("douyin"),
        },
    )

    manifest = run_exports(
        RunConfig(
            cdp_endpoint="http://127.0.0.1:9224",
            output_dir=tmp_path,
            week_start=date(2026, 5, 18),
            download_timeout_seconds=30,
        )
    )

    assert manifest.status == "success"
    assert events[:7] == [
        "ensure:browser",
        "submit:taobao",
        "submit:jd",
        "submit:douyin",
        "collect:taobao",
        "collect:jd",
        "collect:douyin",
    ]


def test_run_exports_continues_submitting_other_platforms_after_submit_failure(tmp_path, monkeypatch):
    events: list[str] = []

    class FakePage:
        def __init__(self, name: str):
            self.name = name
            self.closed = False

        def is_closed(self):
            return self.closed

        def close(self):
            self.closed = True
            events.append(f"close:{self.name}")

    class FakeContext:
        def __init__(self):
            self.pages = []

        def new_page(self):
            page = FakePage(f"page-{len(self.pages) + 1}")
            self.pages.append(page)
            return page

    class FakeBrowser:
        def __init__(self):
            self.contexts = [FakeContext()]

        def close(self):
            events.append("browser:close")

    class FakeChromium:
        def connect_over_cdp(self, _endpoint):
            return FakeBrowser()

    class FakePlaywright:
        chromium = FakeChromium()

    class FakeSyncPlaywright:
        def __enter__(self):
            return FakePlaywright()

        def __exit__(self, *_args):
            return False

    def failing_submitter(page, paths, _start, _end, _timeout_seconds):
        events.append("submit:taobao")
        raise RuntimeError("taobao form timeout")

    def submitter(platform: str):
        def _submit(page, paths, _start, _end, _timeout_seconds):
            events.append(f"submit:{platform}")

            def _collect():
                events.append(f"collect:{platform}")
                raw = tmp_path / f"{platform}-raw.xlsx"
                final = tmp_path / f"{platform}-final.xlsx"
                raw.write_bytes(b"raw")
                final.write_bytes(b"final")
                return ExportedFile(platform, raw, final)

            return PendingExport(platform=platform, page=page, collect=_collect)

        return _submit

    monkeypatch.setattr("finance_automation.runner.sync_playwright", lambda: FakeSyncPlaywright())
    monkeypatch.setattr("finance_automation.runner.ensure_cdp_browser", lambda *_args, **_kwargs: events.append("ensure:browser"))
    monkeypatch.setattr(
        "finance_automation.runner.PLATFORM_SUBMITTERS",
        {
            "taobao": failing_submitter,
            "jd": submitter("jd"),
            "douyin": submitter("douyin"),
        },
    )

    manifest = run_exports(
        RunConfig(
            cdp_endpoint="http://127.0.0.1:9224",
            output_dir=tmp_path,
            week_start=date(2026, 5, 18),
            download_timeout_seconds=30,
        )
    )

    assert manifest.status == "failed"
    assert events[:6] == [
        "ensure:browser",
        "submit:taobao",
        "close:page-1",
        "submit:jd",
        "submit:douyin",
        "collect:jd",
    ]
    assert [item.platform for item in manifest.platforms] == ["taobao", "jd", "douyin"]
