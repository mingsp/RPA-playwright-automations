from __future__ import annotations

from datetime import date

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import move_to_staging, snapshot_files, wait_for_new_download
from ..paths import DeliveryPaths
from ..ui import click_button, click_text, format_date, press_escape, require_not_login_page, set_chrome_download_dir, set_visible_input_values
from ..workbooks import copy_verified_file
from .models import ExportedFile


DOUYIN_URL = "https://life.douyin.com/p/finance/transaction-bills?groupid=1850455515913228"


def _set_week_range(page: Page, start: date, end: date) -> None:
    set_visible_input_values(page, [format_date(start), format_date(end)])
    press_escape(page)


def _ensure_export_options(page: Page) -> None:
    for text in ("到店", "外卖", "账单统计", "账单明细"):
        locator = page.get_by_text(text, exact=True)
        locator.first.wait_for(state="visible", timeout=10_000)
        element = locator.first
        checkbox = element.locator("xpath=ancestor::*[self::label or self::div][1]//input[@type='checkbox']")
        try:
            if checkbox.count() and not checkbox.first.is_checked():
                element.click()
        except Exception:
            element.click()


def export_douyin(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> ExportedFile:
    platform_dir = paths.staging_dir / "douyin"
    set_chrome_download_dir(page, platform_dir)
    page.goto(DOUYIN_URL, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(5_000)
    require_not_login_page(page)

    click_text(page, "日汇总", timeout=15_000)
    _set_week_range(page, start, end)
    try:
        click_button(page, "查询", timeout=10_000)
        page.wait_for_timeout(2_000)
    except Exception:
        pass

    before = snapshot_files(platform_dir)
    click_button(page, "导出账单", timeout=15_000)
    _ensure_export_options(page)
    click_button(page, "确定", timeout=10_000)
    page.wait_for_timeout(3_000)

    try:
        click_button(page, "查看导出记录", timeout=8_000)
    except Exception:
        pass
    page.wait_for_timeout(3_000)

    start_text = format_date(start)
    end_text = format_date(end)
    waited = 0
    while waited < timeout_seconds:
        body = page.locator("body").inner_text(timeout=30_000)
        if start_text in body and end_text in body and "下载" in body:
            page.evaluate(
                """({ start, end }) => {
                  const rows = Array.from(document.querySelectorAll('tr, .ant-table-row, .arco-table-tr, [role="row"], .semi-table-row'));
                  for (const row of rows) {
                    const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
                    if (!text.includes(start) || !text.includes(end) || !text.includes('下载')) continue;
                    const actions = Array.from(row.querySelectorAll('a, button, span, div'))
                      .filter((el) => /下载/.test((el.innerText || '').trim()));
                    const action = actions[actions.length - 1];
                    if (action) { action.click(); return; }
                  }
                }""",
                {"start": start_text, "end": end_text},
            )
            break
        page.reload(wait_until="domcontentloaded", timeout=60_000)
        page.wait_for_timeout(10_000)
        waited += 10
    else:
        raise TimeoutError("Timed out waiting for Douyin export download action.")

    downloaded = wait_for_new_download(platform_dir, before, timeout_seconds=timeout_seconds)
    raw = move_to_staging(downloaded, platform_dir, f"douyin_raw_{compact_date(end)}{downloaded.suffix}")
    final = copy_verified_file(raw, paths.final_file("douyin", ".xlsx"))
    return ExportedFile("douyin", raw, final)

