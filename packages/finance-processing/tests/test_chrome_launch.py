from pathlib import Path

import pytest


def test_ensure_cdp_browser_launches_automation_profile_when_endpoint_is_down(tmp_path, monkeypatch):
    from finance_automation import chrome

    executable = tmp_path / "chrome.exe"
    executable.write_text("", encoding="utf-8")
    automation_profile = tmp_path / "automation-profile"
    calls = []
    checks = iter([False, False, True])

    monkeypatch.setenv("SPANAI_CHROME_USER_DATA_DIR", str(automation_profile))
    monkeypatch.setattr(chrome, "cdp_endpoint_available", lambda *_args, **_kwargs: next(checks))
    monkeypatch.setattr(chrome, "find_chrome_executable", lambda: executable)
    monkeypatch.setattr(chrome.time, "sleep", lambda _seconds: None)

    class FakePopen:
        def __init__(self, args, **kwargs):
            calls.append((args, kwargs))

    monkeypatch.setattr(chrome.subprocess, "Popen", FakePopen)

    chrome.ensure_cdp_browser("http://127.0.0.1:9224", wait_seconds=3, poll_interval_seconds=1)

    args, kwargs = calls[0]
    assert args[0] == str(executable)
    assert "--remote-debugging-address=127.0.0.1" in args
    assert "--remote-debugging-port=9224" in args
    assert f"--user-data-dir={automation_profile}" in args
    assert "--profile-directory=Default" in args
    assert kwargs["stdout"] == chrome.subprocess.DEVNULL


def test_ensure_cdp_browser_raises_clear_error_when_automation_profile_cannot_start(tmp_path, monkeypatch):
    from finance_automation import chrome

    executable = tmp_path / "chrome.exe"
    executable.write_text("", encoding="utf-8")

    monkeypatch.setenv("SPANAI_CHROME_USER_DATA_DIR", str(tmp_path / "automation-profile"))
    monkeypatch.setattr(chrome, "cdp_endpoint_available", lambda *_args, **_kwargs: False)
    monkeypatch.setattr(chrome, "find_chrome_executable", lambda: executable)
    monkeypatch.setattr(chrome.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr(chrome.subprocess, "Popen", lambda *_args, **_kwargs: object())

    with pytest.raises(chrome.ChromeLaunchError, match="automation Chrome profile"):
        chrome.ensure_cdp_browser("http://127.0.0.1:9224", wait_seconds=1, poll_interval_seconds=1)


def test_default_user_data_dir_is_package_local_automation_profile(monkeypatch):
    from finance_automation.chrome import default_user_data_dir

    monkeypatch.delenv("SPANAI_CHROME_USER_DATA_DIR", raising=False)

    assert default_user_data_dir().name == "chrome-profile"
    assert default_user_data_dir().parent.name == "runtime"
