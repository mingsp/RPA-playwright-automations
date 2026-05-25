from __future__ import annotations

import time
from datetime import date
from typing import Any

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import move_to_staging, snapshot_files, wait_for_new_download
from ..paths import DeliveryPaths
from ..ui import click_button, click_text, format_date, press_escape, require_not_login_page, set_chrome_download_dir, set_visible_input_values
from ..workbooks import TAOBAO_BILL_DATE_COLUMNS, TAOBAO_REQUIRED_SHEETS, keep_only_sheets, validate_required_date_columns
from .models import ExportedFile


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
    set_visible_input_values(bill_frame, [format_date(start), format_date(end)])
    press_escape(shell_page)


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
    deadline_hits = 0
    while True:
        rows = bill_frame.locator("body").inner_text(timeout=30_000)
        if "文件生成失败" in rows:
            raise RuntimeError("Taobao export task failed according to export records.")
        if date_keyword in rows and end_keyword in rows and "下载" in rows:
            try:
                bill_frame.evaluate(
                    """({ start, end }) => {
                      const rows = Array.from(document.querySelectorAll('tr, .ant-table-row, .arco-table-tr, [role="row"]'));
                      for (const row of rows) {
                        const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
                        if (!text.includes(start) || !text.includes(end) || !text.includes('下载')) continue;
                        const actions = Array.from(row.querySelectorAll('a, button, span, div'))
                          .filter((el) => (el.innerText || '').trim() === '下载');
                        const action = actions[actions.length - 1];
                        if (action) { action.click(); return; }
                      }
                    }""",
                    {"start": date_keyword, "end": end_keyword},
                )
                break
            except Exception:
                pass
        try:
            click_button(bill_frame, "刷新", timeout=3_000)
        except Exception:
            page.reload(wait_until="domcontentloaded", timeout=60_000)
            bill_frame = _settlement_frame(page)
        page.wait_for_timeout(10_000)
        deadline_hits += 10
        if deadline_hits >= timeout_seconds:
            raise TimeoutError("Timed out waiting for Taobao export download action.")

    downloaded = wait_for_new_download(platform_dir, before, timeout_seconds=timeout_seconds)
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
