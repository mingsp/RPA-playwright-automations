from pathlib import Path

from finance_automation.platforms.models import ExportedFile, PendingExport
from finance_automation.runner import collect_pending_exports


def test_collect_pending_exports_checks_all_pending_tasks_each_poll(tmp_path, monkeypatch):
    calls: list[str] = []

    def make_task(platform: str, ready_after: int) -> PendingExport:
        state = {"attempt": 0}

        def collect():
            state["attempt"] += 1
            calls.append(f"{platform}:{state['attempt']}")
            if state["attempt"] < ready_after:
                return None
            raw = tmp_path / f"{platform}-raw.xlsx"
            final = tmp_path / f"{platform}-final.xlsx"
            raw.write_bytes(b"raw")
            final.write_bytes(b"final")
            return ExportedFile(platform, raw, final)

        return PendingExport(platform=platform, page=None, collect=collect)

    sleeps: list[int] = []
    monkeypatch.setattr("finance_automation.runner.time.sleep", lambda seconds: sleeps.append(seconds))

    results = collect_pending_exports(
        [
            make_task("slow", ready_after=3),
            make_task("fast", ready_after=1),
        ],
        timeout_seconds=30,
        poll_interval_seconds=5,
    )

    assert [result.platform for result in results] == ["fast", "slow"]
    assert calls[:3] == ["slow:1", "fast:1", "slow:2"]
    assert sleeps == [5, 5]
