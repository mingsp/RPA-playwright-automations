from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable

from playwright.sync_api import sync_playwright

from .dates import last_complete_week, parse_week_start, week_end
from .manifest import Manifest, PlatformRun
from .paths import DeliveryPaths, default_output_dir
from .platforms.douyin import export_douyin
from .platforms.jd import export_jd
from .platforms.models import ExportedFile
from .platforms.taobao import export_taobao
from .ui import browser_context


PLATFORM_EXPORTERS: dict[str, Callable[..., ExportedFile]] = {
    "taobao": export_taobao,
    "jd": export_jd,
    "douyin": export_douyin,
}

PLATFORM_ALIASES = {
    "all": ("taobao", "jd", "douyin"),
    "taobao": ("taobao",),
    "jd": ("jd",),
    "douyin": ("douyin",),
}


@dataclass(frozen=True)
class RunConfig:
    cdp_endpoint: str = "http://127.0.0.1:9224"
    output_dir: Path = field(default_factory=default_output_dir)
    platform: str = "all"
    week_start: date | None = None
    download_timeout_seconds: int = 1800
    continue_on_error: bool = False
    close_browser: bool = False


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

    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.connect_over_cdp(config.cdp_endpoint)
        except Exception as exc:
            manifest.status = "failed"
            manifest.platforms.append(PlatformRun(platform="browser", status="failed", error=str(exc)))
            manifest.write(paths.manifest_path)
            return manifest
        context = browser_context(browser)
        for platform in resolve_platforms(config.platform):
            page = context.new_page()
            try:
                result = PLATFORM_EXPORTERS[platform](
                    page,
                    paths,
                    start,
                    end,
                    config.download_timeout_seconds,
                )
                manifest.platforms.append(
                    PlatformRun(
                        platform=platform,
                        status="success",
                        raw_file=str(result.raw_file),
                        final_file=str(result.final_file),
                        extra=result.extra,
                    )
                )
            except Exception as exc:
                manifest.platforms.append(PlatformRun(platform=platform, status="failed", error=str(exc)))
                manifest.status = "failed"
                manifest.write(paths.manifest_path)
                if not config.continue_on_error:
                    if not page.is_closed():
                        page.close()
                    break
            finally:
                if not page.is_closed():
                    page.close()
            manifest.write(paths.manifest_path)
        if config.close_browser:
            browser.close()

    if any(item.status == "failed" for item in manifest.platforms):
        manifest.status = "failed"
    else:
        manifest.status = "success"
    manifest.write(paths.manifest_path)
    return manifest
