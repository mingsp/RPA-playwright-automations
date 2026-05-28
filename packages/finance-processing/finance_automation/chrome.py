from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import urlopen


class ChromeLaunchError(RuntimeError):
    pass


def cdp_endpoint_available(endpoint: str, timeout_seconds: float = 2) -> bool:
    url = endpoint.rstrip("/") + "/json/version"
    try:
        with urlopen(url, timeout=timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, URLError, TimeoutError, json.JSONDecodeError):
        return False
    return bool(payload.get("webSocketDebuggerUrl") or payload.get("Browser"))


def ensure_cdp_browser(
    endpoint: str,
    *,
    wait_seconds: int = 20,
    poll_interval_seconds: float = 1,
) -> None:
    if cdp_endpoint_available(endpoint):
        return

    chrome = find_chrome_executable()
    host, port = _endpoint_host_port(endpoint)
    args = [
        str(chrome),
        f"--remote-debugging-address={host}",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={default_user_data_dir()}",
        f"--profile-directory={os.environ.get('SPANAI_CHROME_PROFILE_DIRECTORY', 'Default')}",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-popup-blocking",
    ]
    default_user_data_dir().mkdir(parents=True, exist_ok=True)
    subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        if cdp_endpoint_available(endpoint):
            return
        time.sleep(poll_interval_seconds)

    raise ChromeLaunchError(
        "Could not start the automation Chrome profile. "
        "Close other Chrome windows using the same automation profile, then run the task again."
    )


def find_chrome_executable() -> Path:
    configured = os.environ.get("SPANAI_CHROME_EXECUTABLE")
    if configured:
        path = Path(configured)
        if path.exists():
            return path

    for candidate in _chrome_candidates():
        if candidate.exists():
            return candidate
    raise ChromeLaunchError("Google Chrome was not found on this computer.")


def default_user_data_dir() -> Path:
    configured = os.environ.get("SPANAI_CHROME_USER_DATA_DIR")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[1] / "runtime" / "chrome-profile"


def _chrome_candidates() -> tuple[Path, ...]:
    if os.name == "nt":
        return tuple(
            Path(value)
            for value in (
                os.environ.get("ProgramFiles", "") + r"\Google\Chrome\Application\chrome.exe",
                os.environ.get("ProgramFiles(x86)", "") + r"\Google\Chrome\Application\chrome.exe",
                os.environ.get("LOCALAPPDATA", "") + r"\Google\Chrome\Application\chrome.exe",
            )
            if value.strip("\\")
        )
    if sys.platform == "darwin":
        return (Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),)
    return (Path("/usr/bin/google-chrome"), Path("/usr/bin/chromium"), Path("/usr/bin/chromium-browser"))


def _endpoint_host_port(endpoint: str) -> tuple[str, int]:
    parsed = urlparse(endpoint)
    host = parsed.hostname or "127.0.0.1"
    if parsed.port:
        return host, parsed.port
    return host, 443 if parsed.scheme == "https" else 80
