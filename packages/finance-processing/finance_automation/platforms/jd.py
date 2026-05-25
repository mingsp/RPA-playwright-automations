from __future__ import annotations

import shutil
from datetime import date

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import move_to_staging, snapshot_files, wait_for_new_download
from ..paths import DeliveryPaths
from ..ui import click_button, click_text, format_date, press_escape, require_not_login_page, row_texts, set_chrome_download_dir, set_visible_input_values
from ..workbooks import copy_verified_file, extract_single_excel_from_zip
from .models import ExportedFile


JD_URL = "https://store.jddj.com/v3/financial/statement/newDownload"


def _jd_export_failed(rows: list[str], end_compact: str) -> bool:
    failure_tokens = ("导出失败", "生成失败", "下载失败")
    return any(end_compact in row and any(token in row for token in failure_tokens) for row in rows)


def _jd_export_ready(rows: list[str], end_compact: str) -> bool:
    return any(end_compact in row and "下载" in row and not _jd_export_failed([row], end_compact) for row in rows)


def _set_week_range(page: Page, start: date, end: date) -> None:
    click_text(page, "自定义", timeout=10_000)
    page.wait_for_timeout(500)
    values = [
        f"{format_date(start)} 00:00:00",
        f"{format_date(end)} 23:59:59",
    ]
    set_visible_input_values(page, values)
    press_escape(page)


def export_jd(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> ExportedFile:
    platform_dir = paths.staging_dir / "jd"
    set_chrome_download_dir(page, platform_dir)
    page.goto(JD_URL, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(5_000)
    require_not_login_page(page)

    click_text(page, "秒送账单下载", timeout=15_000)
    click_text(page, "订单明细", timeout=10_000)
    click_text(page, "全部", timeout=10_000)
    click_text(page, "账期时间", timeout=10_000)
    _set_week_range(page, start, end)

    before = snapshot_files(platform_dir)
    click_button(page, "账单导出", timeout=15_000)
    page.wait_for_timeout(3_000)

    end_compact = compact_date(end)
    waited = 0
    while waited < timeout_seconds:
        rows = row_texts(page)
        if _jd_export_failed(rows, end_compact):
            raise RuntimeError("JD export task failed according to export records.")
        if _jd_export_ready(rows, end_compact):
            page.evaluate(
                """(keyword) => {
                  const rows = Array.from(document.querySelectorAll('tr, .ant-table-row, .arco-table-tr, [role="row"]'));
                  for (const row of rows) {
                    const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
                    if (!text.includes(keyword) || !text.includes('下载')) continue;
                    const actions = Array.from(row.querySelectorAll('a, button, span, div'))
                      .filter((el) => (el.innerText || '').trim() === '下载');
                    const action = actions[actions.length - 1];
                    if (action) { action.click(); return; }
                  }
                }""",
                end_compact,
            )
            break
        try:
            click_button(page, "刷新", timeout=3_000)
        except Exception:
            page.reload(wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(10_000)
        waited += 10
    else:
        raise TimeoutError("Timed out waiting for JD export download action.")

    downloaded = wait_for_new_download(platform_dir, before, timeout_seconds=timeout_seconds)
    raw = move_to_staging(downloaded, platform_dir, f"jd_raw_{compact_date(end)}{downloaded.suffix}")
    if raw.suffix.lower() == ".zip":
        extracted = extract_single_excel_from_zip(raw, platform_dir / "unzipped")
    else:
        extracted = raw
    final = copy_verified_file(extracted, paths.final_file("jd", ".xlsx"))
    return ExportedFile("jd", raw, final, {"source_excel": str(extracted)})
