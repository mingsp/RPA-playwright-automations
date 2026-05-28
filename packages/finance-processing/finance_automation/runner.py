from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

from playwright.sync_api import sync_playwright

from .chrome import ensure_cdp_browser
from .dates import last_complete_week, parse_week_start, week_end
from .manifest import Manifest, PlatformRun
from .paths import DeliveryPaths, default_output_dir
from .platforms.douyin import export_douyin, submit_douyin_export
from .platforms.jd import export_jd, submit_jd_export
from .platforms.models import ExportedFile, PendingExport
from .platforms.taobao import export_taobao, submit_taobao_export
from .ui import browser_context


PLATFORM_EXPORTERS: dict[str, Callable[..., ExportedFile]] = {
    "taobao": export_taobao,
    "jd": export_jd,
    "douyin": export_douyin,
}

PLATFORM_SUBMITTERS: dict[str, Callable[..., PendingExport]] = {
    "taobao": submit_taobao_export,
    "jd": submit_jd_export,
    "douyin": submit_douyin_export,
}

PLATFORM_ALIASES = {
    "all": ("taobao", "jd", "douyin"),
    "taobao": ("taobao",),
    "jd": ("jd",),
    "douyin": ("douyin",),
}


class PendingExportError(RuntimeError):
    def __init__(self, platform: str, cause: Exception) -> None:
        super().__init__(str(cause))
        self.platform = platform
        self.cause = cause


@dataclass(frozen=True)
class RunConfig:
    cdp_endpoint: str = "http://127.0.0.1:9224"
    output_dir: Path = field(default_factory=default_output_dir)
    platform: str = "all"
    week_start: date | None = None
    download_timeout_seconds: int = 1800
    continue_on_error: bool = False
    close_browser: bool = False
    auto_launch_browser: bool = True


def resolve_week(week_start_value: str | None = None) -> tuple[date, date]:
    if week_start_value:
        start = parse_week_start(week_start_value)
        return start, week_end(start)
    return last_complete_week()


def resolve_platforms(platform: str) -> tuple[str, ...]:
    key = platform.lower()
    if key not in PLATFORM_ALIASES:
        raise ValueError(f"Unsupported platform {platform}. Expected one of: {', '.join(PLATFORM_ALIASES)}")
    return PLATFORM_ALIASES[key]


def collect_pending_exports(
    pending_exports: list[PendingExport],
    timeout_seconds: int,
    poll_interval_seconds: int = 5,
) -> list[ExportedFile]:
    deadline = time.monotonic() + timeout_seconds
    pending = list(pending_exports)
    completed: list[ExportedFile] = []
    last_pending = [task.platform for task in pending]
    while pending and time.monotonic() < deadline:
        next_pending: list[PendingExport] = []
        for task in pending:
            try:
                result = task.collect()
            except Exception as exc:
                raise PendingExportError(task.platform, exc) from exc
            if result is None:
                next_pending.append(task)
            else:
                completed.append(result)
        pending = next_pending
        last_pending = [task.platform for task in pending]
        if pending:
            time.sleep(poll_interval_seconds)
    if pending:
        raise TimeoutError(f"Timed out waiting for export tasks: {', '.join(last_pending)}")
    return completed


def run_exports(config: RunConfig) -> Manifest:
    start, end = (config.week_start, week_end(config.week_start)) if config.week_start else last_complete_week()
    paths = DeliveryPaths(config.output_dir, start, end)
    paths.prepare()

    manifest = Manifest(
        status="running",
        week_start=start.isoformat(),
        week_end=end.isoformat(),
        output_dir=str(paths.week_dir),
    )
    manifest.write(paths.manifest_path)

    try:
        if config.auto_launch_browser:
            ensure_cdp_browser(config.cdp_endpoint)
    except Exception as exc:
        manifest.status = "failed"
        manifest.platforms.append(PlatformRun(platform="browser", status="failed", error=str(exc)))
        manifest.write(paths.manifest_path)
        return manifest

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.connect_over_cdp(config.cdp_endpoint)
        except Exception as exc:
            manifest.status = "failed"
            manifest.platforms.append(PlatformRun(platform="browser", status="failed", error=str(exc)))
            manifest.write(paths.manifest_path)
            return manifest
        context = browser_context(browser)
        pending_exports: list[PendingExport] = []
        for platform in resolve_platforms(config.platform):
            page = context.new_page()
            try:
                pending = PLATFORM_SUBMITTERS[platform](
                    page,
                    paths,
                    start,
                    end,
                    config.download_timeout_seconds,
                )
                pending_exports.append(pending)
            except Exception as exc:
                manifest.platforms.append(PlatformRun(platform=platform, status="failed", error=str(exc)))
                manifest.status = "failed"
                manifest.write(paths.manifest_path)
                if not page.is_closed():
                    page.close()
                if not config.continue_on_error:
                    break
            manifest.write(paths.manifest_path)

        if pending_exports:
            try:
                results = collect_pending_exports(pending_exports, config.download_timeout_seconds)
                for result in results:
                    manifest.platforms.append(
                        PlatformRun(
                            platform=result.platform,
                            status="success",
                            raw_file=str(result.raw_file),
                            final_file=str(result.final_file),
                            extra=result.extra,
                        )
                    )
                    manifest.write(paths.manifest_path)
            except PendingExportError as exc:
                manifest.platforms.append(
                    PlatformRun(platform=exc.platform, status="failed", error=str(exc.cause))
                )
                manifest.status = "failed"
                manifest.write(paths.manifest_path)
            except Exception as exc:
                manifest.platforms.append(PlatformRun(platform="collector", status="failed", error=str(exc)))
                manifest.status = "failed"
                manifest.write(paths.manifest_path)
            finally:
                for task in pending_exports:
                    page = task.page
                    if page is not None and not page.is_closed():
                        page.close()
        if config.close_browser:
            browser.close()

    if any(item.status == "failed" for item in manifest.platforms):
        manifest.status = "failed"
    else:
        manifest.status = "success"
    manifest.write(paths.manifest_path)
    return manifest
