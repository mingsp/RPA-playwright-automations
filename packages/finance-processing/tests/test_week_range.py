from datetime import date

from finance_automation.dates import last_complete_week, parse_week_start
from finance_automation.runner import RunConfig, run_exports


def test_last_complete_week_returns_previous_monday_to_sunday_for_a_monday():
    start, end = last_complete_week(date(2026, 5, 25))

    assert start == date(2026, 5, 18)
    assert end == date(2026, 5, 24)


def test_last_complete_week_returns_same_previous_week_for_midweek():
    start, end = last_complete_week(date(2026, 5, 27))

    assert start == date(2026, 5, 18)
    assert end == date(2026, 5, 24)


def test_parse_week_start_requires_monday():
    assert parse_week_start("2026-05-18") == date(2026, 5, 18)

    try:
        parse_week_start("2026-05-19")
    except ValueError as exc:
        assert "must be a Monday" in str(exc)
    else:
        raise AssertionError("Expected non-Monday week start to fail")


def test_run_exports_writes_failed_manifest_when_cdp_connection_fails(tmp_path, monkeypatch):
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
