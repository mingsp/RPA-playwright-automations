from __future__ import annotations

import re
import time
from datetime import date

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import download_url_to_file
from ..paths import DeliveryPaths
from ..ui import (
    click_button,
    click_text,
    format_date,
    goto_with_retries,
    press_escape,
    set_chrome_download_dir,
    wait_for_any_text,
    wait_for_manual_login,
)
from ..workbooks import JD_BILL_DATE_COLUMNS, copy_verified_file, extract_single_excel_from_zip, validate_required_date_columns
from .models import ExportedFile, PendingExport


JD_URL = "https://store.jddj.com/v3/financial/statement/newDownload"
JD_RECORD_RESPONSE_MARKER = "getDownloadRecord"
JD_EXPORT_RESPONSE_MARKER = "searchForDownload"


def _jd_export_failed(rows: list[str], end_compact: str) -> bool:
    failure_tokens = ("导出失败", "生成失败", "下载失败")
    return any(end_compact in row and any(token in row for token in failure_tokens) for row in rows)


def _jd_export_ready(rows: list[str], end_compact: str) -> bool:
    return any(end_compact in row and "下载" in row and not _jd_export_failed([row], end_compact) for row in rows)


def _latest_jd_record_id(rows: list[str], end_compact: str) -> str | None:
    for row in rows:
        if end_compact not in row or "对账单下载" not in row:
            continue
        match = re.match(r"\s*(\d+)\b", row)
        if match:
            return match.group(1)
    return None


def _jd_record_download_url(record: dict) -> str | None:
    for child in record.get("childUrlList") or []:
        url = child.get("resUrl")
        if url:
            return str(url)
    url = record.get("url")
    return str(url) if url else None


def _jd_record_matches(record: dict, end_compact: str) -> bool:
    return end_compact in str(record.get("name") or "")


def _jd_record_failed(record: dict) -> bool:
    status = record.get("processStatus")
    status_text = str(record.get("processStatusDesc") or "")
    return status in {3, "3"} or any(token in status_text for token in ("导出失败", "生成失败", "下载失败"))


def _jd_matching_ready_record(records: list[dict], end_compact: str, target_record_id: str | None = None) -> dict | None:
    candidates = [record for record in records if _jd_record_matches(record, end_compact)]
    if target_record_id:
        targeted = [record for record in candidates if str(record.get("id")) == str(target_record_id)]
        if targeted:
            candidates = targeted
    for record in candidates:
        if _jd_record_failed(record):
            continue
        if record.get("processStatus") in {2, "2"} and _jd_record_download_url(record):
            return record
    return None


def _dismiss_jd_popups(page: Page) -> None:
    page.evaluate(
        """() => {
          for (const selector of ['.jd-overlay.is-message-box', '.ux-overlay-dialog', '.ux-overlay', '.ux-score-dialog']) {
            for (const el of document.querySelectorAll(selector)) {
              const target = el.closest('.jd-overlay, .ux-overlay, .ux-overlay-dialog') || el;
              target.remove();
            }
          }
        }"""
    )
    press_escape(page)


def _visible_range_panel_selector() -> str:
    return '.el-picker__popper[aria-hidden="false"]'


def _set_range_panel_value(page: Page, start: date, end: date) -> None:
    panel = page.locator(_visible_range_panel_selector()).filter(has=page.locator(".el-date-range-picker.has-time"))
    panel.first.wait_for(state="visible", timeout=10_000)
    values = [
        format_date(start),
        "00:00:00",
        format_date(end),
        "23:59:59",
    ]
    inputs = panel.locator("input.el-input__inner")
    page.wait_for_function(
        """(selector) => {
          const panels = Array.from(document.querySelectorAll(selector));
          return panels.some((panel) => panel.querySelectorAll('input.el-input__inner').length >= 4);
        }""",
        arg=_visible_range_panel_selector(),
        timeout=10_000,
    )
    if inputs.count() < len(values):
        raise RuntimeError("JD date range panel did not expose the expected date/time inputs.")
    for index, value in enumerate(values):
        item = inputs.nth(index)
        item.click(force=True)
        page.keyboard.press("Control+A")
        page.keyboard.type(value)
        page.wait_for_timeout(150)
    page.evaluate(
        """() => {
          const panel = document.querySelector('.el-popper[aria-hidden="false"]');
          if (!panel) throw new Error('JD date range panel is not open.');
          const buttons = Array.from(panel.querySelectorAll('button.el-picker-panel__link-btn'));
          const confirm = buttons[buttons.length - 1];
          if (!confirm) throw new Error('JD date range confirm button was not found.');
          confirm.click();
        }"""
    )
    page.wait_for_timeout(800)


def _set_week_range(page: Page, start: date, end: date) -> None:
    _dismiss_jd_popups(page)
    page.locator(".biz-download-date").first.locator("label").nth(1).click(force=True, timeout=10_000)
    page.wait_for_timeout(500)
    _dismiss_jd_popups(page)
    page.locator(".biz-download-date").first.locator("input.el-range-input").first.click(force=True, timeout=10_000)
    page.wait_for_timeout(500)
    _set_range_panel_value(page, start, end)
    _dismiss_jd_popups(page)
    expected = [f"{format_date(start)} 00:00:00", f"{format_date(end)} 23:59:59"]
    actual = page.locator(".biz-download-date").first.locator("input.el-range-input").evaluate_all(
        "(inputs) => inputs.map((input) => input.value)"
    )
    if actual[:2] != expected:
        raise RuntimeError(f"JD date range was not applied. Expected {expected}, got {actual[:2]}")


def _refresh_jd_records(page: Page) -> list[dict]:
    _dismiss_jd_popups(page)
    with page.expect_response(lambda response: JD_RECORD_RESPONSE_MARKER in response.url, timeout=20_000) as response_info:
        click_button(page, "刷新", timeout=8_000)
    payload = response_info.value.json()
    return list(((payload.get("result") or {}).get("resultList") or []))


def _record_ids(records: list[dict], end_compact: str) -> set[str]:
    return {str(record.get("id")) for record in records if record.get("id") and _jd_record_matches(record, end_compact)}


def _wait_for_jd_download_record(
    page: Page,
    end_compact: str,
    before_ids: set[str],
    timeout_seconds: int,
) -> dict:
    deadline = time.monotonic() + timeout_seconds
    target_record_id: str | None = None
    last_records: list[dict] = []
    while time.monotonic() < deadline:
        records = _refresh_jd_records(page)
        last_records = records
        new_records = [
            record
            for record in records
            if _jd_record_matches(record, end_compact) and str(record.get("id")) not in before_ids
        ]
        if new_records and not target_record_id:
            target_record_id = str(new_records[0].get("id"))
        failed = [
            record
            for record in records
            if _jd_record_matches(record, end_compact)
            and (not target_record_id or str(record.get("id")) == target_record_id)
            and _jd_record_failed(record)
        ]
        if failed:
            raise RuntimeError(f"JD export task failed according to export records: {failed[0]}")
        record = _jd_matching_ready_record(records, end_compact, target_record_id)
        if record and (not target_record_id or str(record.get("id")) == target_record_id):
            return record
        page.wait_for_timeout(10_000)
    raise TimeoutError(f"Timed out waiting for JD export URL. Recent records: {last_records[:3]}")


def export_jd(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> ExportedFile:
    task = submit_jd_export(page, paths, start, end, timeout_seconds)
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        result = task.collect()
        if result:
            return result
        page.wait_for_timeout(5_000)
    raise TimeoutError("Timed out waiting for JD export task.")


def submit_jd_export(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> PendingExport:
    platform_dir = paths.staging_dir / "jd"
    set_chrome_download_dir(page, platform_dir)
    goto_with_retries(page, JD_URL, "京东秒送")
    page.wait_for_timeout(5_000)
    wait_for_manual_login(
        page,
        "京东秒送",
        lambda: any(text in page.locator("body").inner_text(timeout=5_000) for text in ("秒送账单下载", "账单下载")),
    )

    wait_for_any_text(page, ("秒送账单下载", "账单下载"), timeout_seconds=60)
    click_text(page, "秒送账单下载", timeout=60_000)
    click_text(page, "订单明细", timeout=10_000)
    click_text(page, "全部", timeout=10_000)
    click_text(page, "账期时间", timeout=10_000)
    _set_week_range(page, start, end)

    end_compact = compact_date(end)
    before_ids = _record_ids(_refresh_jd_records(page), end_compact)
    with page.expect_response(lambda response: JD_EXPORT_RESPONSE_MARKER in response.url, timeout=30_000) as response_info:
        click_button(page, "账单导出", timeout=15_000)
    export_response = response_info.value.json()
    if str(export_response.get("code")) != "0":
        raise RuntimeError(f"JD export request failed: {export_response}")

    target_record_id: str | None = None

    def collect() -> ExportedFile | None:
        nonlocal target_record_id
        page.bring_to_front()
        records = _refresh_jd_records(page)
        new_records = [
            record
            for record in records
            if _jd_record_matches(record, end_compact) and str(record.get("id")) not in before_ids
        ]
        if new_records and not target_record_id:
            target_record_id = str(new_records[0].get("id"))
        failed = [
            record
            for record in records
            if _jd_record_matches(record, end_compact)
            and (not target_record_id or str(record.get("id")) == target_record_id)
            and _jd_record_failed(record)
        ]
        if failed:
            raise RuntimeError(f"JD export task failed according to export records: {failed[0]}")
        record = _jd_matching_ready_record(records, end_compact, target_record_id)
        if not record or (target_record_id and str(record.get("id")) != target_record_id):
            return None
        download_url = _jd_record_download_url(record)
        if not download_url:
            raise RuntimeError(f"JD export record did not include a download URL: {record}")
        raw = download_url_to_file(download_url, platform_dir / f"jd_raw_{compact_date(end)}.zip", timeout_seconds)
        if raw.suffix.lower() == ".zip":
            extracted = extract_single_excel_from_zip(raw, platform_dir / "unzipped")
        else:
            extracted = raw
        final = copy_verified_file(extracted, paths.final_file("jd", ".xlsx"))
        billing_period_validation = validate_required_date_columns(final, JD_BILL_DATE_COLUMNS, start, end)
        return ExportedFile(
            "jd",
            raw,
            final,
            {
                "source_excel": str(extracted),
                "record_id": str(record.get("id")),
                "billing_period_validation": billing_period_validation,
            },
        )

    return PendingExport(platform="jd", page=page, collect=collect)
