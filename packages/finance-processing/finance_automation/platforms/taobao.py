from __future__ import annotations

import time
from datetime import date
from typing import Any

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import TEMP_DOWNLOAD_SUFFIXES, move_to_staging, new_download_candidates, snapshot_files, validate_download
from ..paths import DeliveryPaths
from ..ui import click_button, click_text, format_date, press_escape, require_not_login_page, set_chrome_download_dir
from ..workbooks import TAOBAO_BILL_DATE_COLUMNS, TAOBAO_REQUIRED_SHEETS, keep_only_sheets, validate_required_date_columns
from .models import ExportedFile, PendingExport


TAOBAO_URL = "https://nr.ele.me/app/eleme-nr-bfe-newretail/common-next#/pc/storeBillsPc/exportSupplier"


def _settlement_frame(page: Page, timeout_seconds: int = 30) -> Any:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        for frame in page.frames:
            if "eb_settlement_bill" in frame.url:
                return frame
        page.wait_for_timeout(500)
    frame_urls = [frame.url for frame in page.frames]
    raise RuntimeError(f"Taobao settlement bill iframe not found. Frames: {frame_urls}")


def _set_week_range(shell_page: Page, bill_frame: Any, start: date, end: date) -> None:
    bill_frame.get_by_text("账单时间", exact=False).first.wait_for(state="visible", timeout=30_000)
    _select_taobao_date_range(shell_page, bill_frame, start, end)
    press_escape(shell_page)
    _verify_taobao_date_range(bill_frame, start, end)


def _select_taobao_date_range(shell_page: Page, bill_frame: Any, start: date, end: date) -> None:
    bill_frame.locator('input[placeholder="开始日期"]').click(timeout=10_000)
    shell_page.wait_for_timeout(500)
    for index, value in enumerate((start, end)):
        _click_taobao_date_cell(bill_frame, format_date(value))
        _wait_for_taobao_date_value(shell_page, bill_frame, index, format_date(value))


def _click_taobao_date_cell(bill_frame: Any, value: str) -> None:
    selector = f'.ant-picker-dropdown td[title="{value}"] .ant-picker-cell-inner'
    if hasattr(bill_frame, "evaluate"):
        clicked = bill_frame.evaluate(
            """(selector) => {
              const candidates = Array.from(document.querySelectorAll(selector))
                .filter((el) => {
                  const rect = el.getBoundingClientRect();
                  const style = window.getComputedStyle(el);
                  return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
                });
              const target = candidates[0];
              if (!target) return false;
              target.click();
              return true;
            }""",
            selector,
        )
        if clicked:
            return
    bill_frame.locator(selector).click(timeout=10_000)


def _taobao_date_values(bill_frame: Any) -> list[str]:
    return list(
        bill_frame.evaluate(
            """() => Array.from(document.querySelectorAll('input'))
              .filter((input) => input.placeholder.includes('日期'))
              .map((input) => input.value)
            """
        )
    )


def _wait_for_taobao_date_value(
    shell_page: Page,
    bill_frame: Any,
    index: int,
    expected: str,
    timeout_seconds: int = 10,
) -> None:
    if not hasattr(bill_frame, "evaluate"):
        shell_page.wait_for_timeout(500)
        return
    deadline = time.monotonic() + timeout_seconds
    last_values: list[str] = []
    while time.monotonic() < deadline:
        last_values = _taobao_date_values(bill_frame)
        if len(last_values) > index and last_values[index] == expected:
            return
        shell_page.wait_for_timeout(300)
    raise RuntimeError(f"Taobao date input {index} was not applied. Expected {expected}, got {last_values}")


def _verify_taobao_date_range(bill_frame: Any, start: date, end: date) -> None:
    if not hasattr(bill_frame, "evaluate"):
        return
    expected = [format_date(start), format_date(end)]
    actual = _taobao_date_values(bill_frame)
    if actual[:2] != expected:
        raise RuntimeError(f"Taobao date range was not applied. Expected {expected}, got {actual[:2]}")


def _select_all_store_and_city(shell_page: Page, bill_frame: Any) -> None:
    try:
        bill_frame.get_by_text("门店名称", exact=False).first.wait_for(timeout=5_000)
        click_text(bill_frame, "门店名称", timeout=5_000)
    except Exception:
        pass
    try:
        bill_frame.get_by_text("全部", exact=True).first.click(timeout=3_000)
    except Exception:
        pass
    press_escape(shell_page)


def _open_export_records(page: Page) -> None:
    try:
        click_text(page, "查看导出文件", timeout=8_000)
    except Exception:
        try:
            click_text(page, "下载中心", timeout=8_000)
        except Exception:
            pass
    page.wait_for_timeout(2_000)


def export_taobao(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> ExportedFile:
    task = submit_taobao_export(page, paths, start, end, timeout_seconds)
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        result = task.collect()
        if result:
            return result
        page.wait_for_timeout(5_000)
    raise TimeoutError("Timed out waiting for Taobao export task.")


def submit_taobao_export(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> PendingExport:
    platform_dir = paths.staging_dir / "taobao"
    set_chrome_download_dir(page, platform_dir)
    page.goto(TAOBAO_URL, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(5_000)
    require_not_login_page(page)
    bill_frame = _settlement_frame(page)

    _set_week_range(page, bill_frame, start, end)
    _select_all_store_and_city(page, bill_frame)
    click_button(bill_frame, "搜索", timeout=10_000)
    page.wait_for_timeout(2_000)

    before = snapshot_files(platform_dir)
    click_button(bill_frame, "导出全部账单", timeout=15_000)
    page.wait_for_timeout(3_000)
    _open_export_records(bill_frame)

    date_keyword = f"{format_date(start)}"
    end_keyword = f"{format_date(end)}"
    state: dict[str, Any] = {
        "download_clicked": False,
        "last_size": {},
        "stable_count": {},
    }

    def collect() -> ExportedFile | None:
        nonlocal bill_frame
        page.bring_to_front()
        if not state["download_clicked"]:
            set_chrome_download_dir(page, platform_dir)
            if _click_ready_taobao_download(bill_frame, date_keyword, end_keyword):
                state["download_clicked"] = True
            else:
                try:
                    click_button(bill_frame, "刷新", timeout=3_000)
                except Exception:
                    page.reload(wait_until="domcontentloaded", timeout=60_000)
                    bill_frame = _settlement_frame(page)
                return None
        downloaded = _completed_taobao_download(
            platform_dir,
            before,
            state["last_size"],
            state["stable_count"],
        )
        if not downloaded:
            return None
        raw = move_to_staging(downloaded, platform_dir, f"taobao_raw_{compact_date(end)}{downloaded.suffix}")
        final = keep_only_sheets(raw, paths.final_file("taobao", ".xlsx"), TAOBAO_REQUIRED_SHEETS)
        bill_date_validation = validate_required_date_columns(final, TAOBAO_BILL_DATE_COLUMNS, start, end)
        return ExportedFile(
            "taobao",
            raw,
            final,
            {
                "kept_sheets": list(TAOBAO_REQUIRED_SHEETS),
                "bill_date_validation": bill_date_validation,
            },
        )

    return PendingExport(platform="taobao", page=page, collect=collect)


def _click_ready_taobao_download(bill_frame: Any, date_keyword: str, end_keyword: str) -> bool:
    try:
        rows = bill_frame.locator("body").inner_text(timeout=30_000)
        if "文件生成失败" in rows:
            raise RuntimeError("Taobao export task failed according to export records.")
        if date_keyword in rows and end_keyword in rows and "下载" in rows:
            return bool(
                bill_frame.evaluate(
                    """({ start, end }) => {
                      const rows = Array.from(document.querySelectorAll('tr, .ant-table-row, .arco-table-tr, [role="row"]'));
                      for (const row of rows) {
                        const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
                        if (!text.includes(start) || !text.includes(end) || !text.includes('下载')) continue;
                        const actions = Array.from(row.querySelectorAll('a, button, span, div'))
                          .filter((el) => (el.innerText || '').trim() === '下载');
                        const action = actions[actions.length - 1];
                        if (action) { action.click(); return true; }
                      }
                      return false;
                    }""",
                    {"start": date_keyword, "end": end_keyword},
                )
            )
    except Exception:
        raise
    return False


def _completed_taobao_download(
    platform_dir,
    before,
    last_size: dict[str, int],
    stable_count: dict[str, int],
):
    temp_files = [
        path
        for path in platform_dir.iterdir()
        if path.is_file() and path.suffix.lower() in TEMP_DOWNLOAD_SUFFIXES
    ]
    if temp_files:
        return None
    for path in new_download_candidates(platform_dir, before):
        size = path.stat().st_size
        key = str(path)
        stable_count[key] = stable_count.get(key, 0) + 1 if last_size.get(key) == size else 1
        last_size[key] = size
        if stable_count[key] >= 2:
            validate_download(path)
            return path
    return None
