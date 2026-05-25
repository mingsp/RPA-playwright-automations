from __future__ import annotations

import time
from datetime import date

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import download_url_to_file
from ..paths import DeliveryPaths
from ..ui import format_date, press_escape, require_not_login_page, set_chrome_download_dir
from ..workbooks import copy_verified_file
from .models import ExportedFile, PendingExport


DOUYIN_URL = "https://life.douyin.com/p/finance/transaction-bills?groupid=1850455515913228"
DOUYIN_EXPORT_RECORDS_URL = "https://life.douyin.com/p/fulfillsettle/export_records/801?groupid=1850455515913228"
DOUYIN_ASYNC_DOWNLOAD_MARKER = "download_bill_async"
DOUYIN_DOWNLOAD_LIST_MARKER = "download/list"


def _douyin_record_download_url(record: dict) -> str | None:
    url = record.get("file_url")
    return str(url) if url else None


def _douyin_record_failed(record: dict) -> bool:
    status = record.get("status")
    status_text = str(record.get("status_msg") or record.get("status_desc") or "")
    return status in {3, "3"} or any(token in status_text for token in ("失败", "删除", "过期"))


def _douyin_matching_ready_record(records: list[dict], file_name: str, target_download_id: str | None = None) -> dict | None:
    candidates = [record for record in records if str(record.get("file_name") or "") == file_name]
    if target_download_id:
        targeted = [record for record in candidates if str(record.get("download_id")) == str(target_download_id)]
        if targeted:
            candidates = targeted
    for record in candidates:
        if _douyin_record_failed(record):
            continue
        if record.get("status") in {2, "2"} and _douyin_record_download_url(record):
            return record
    return None


def _remove_douyin_skeleton(page: Page) -> None:
    page.evaluate(
        """() => {
          const skeleton = document.querySelector('#skeleton-container');
          if (skeleton) skeleton.remove();
        }"""
    )


def _click_douyin_text(page: Page, text: str, timeout_seconds: int = 15) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        clicked = page.evaluate(
            """(text) => {
              const candidates = Array.from(document.querySelectorAll('button, a, span, div, label'))
                .filter((el) => (el.innerText || '').replace(/\\s+/g, ' ').trim() === text)
                .filter((el) => {
                  const rect = el.getBoundingClientRect();
                  const style = window.getComputedStyle(el);
                  return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
                });
              const target = candidates[candidates.length - 1];
              if (!target) return false;
              target.click();
              return true;
            }""",
            text,
        )
        if clicked:
            return
        page.wait_for_timeout(500)
    raise TimeoutError(f"Visible Douyin text not found: {text}")


def _set_week_range(page: Page, start: date, end: date) -> None:
    _remove_douyin_skeleton(page)
    page.evaluate(
        """() => {
          const input = Array.from(document.querySelectorAll('input'))
            .find((item) => /^\\d{4}-\\d{2}-\\d{2}/.test(item.value || ''));
          if (!input) throw new Error('Douyin date range input was not found.');
          const picker = input.closest('.byted-date-picker');
          const trigger = picker && picker.querySelector('.byted-popper-trigger');
          if (!trigger) throw new Error('Douyin date range trigger was not found.');
          trigger.click();
        }"""
    )
    page.wait_for_timeout(800)
    for value in (start, end):
        point = page.evaluate(
            """({ year, month, day }) => {
              const popovers = Array.from(document.querySelectorAll('.byted-popover-wrapper'))
                .filter((item) => item.querySelectorAll('.byted-date-col').length > 20);
              const popover = popovers[popovers.length - 1];
              if (!popover) throw new Error('Douyin date picker popover was not found.');
              const views = Array.from(popover.querySelectorAll('.byted-date-view'));
              for (const view of views) {
                const title = view.querySelector('.byted-date-title');
                const nums = ((title && title.innerText) || '').match(/\\d+/g) || [];
                if (Number(nums[0]) !== year || Number(nums[1]) !== month) continue;
                const candidates = Array.from(view.querySelectorAll('.byted-date-col'))
                  .filter((item) => (item.innerText || '').trim() === String(day))
                  .filter((item) => !String(item.className).includes('disabled'));
                const target = candidates[0];
                if (target) {
                  const rect = target.getBoundingClientRect();
                  return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
                }
              }
              throw new Error(`Douyin date ${year}-${month}-${day} was not visible.`);
            }""",
            {"year": value.year, "month": value.month, "day": value.day},
        )
        page.mouse.click(point["x"], point["y"])
        page.wait_for_timeout(800)
    press_escape(page)
    actual = page.evaluate(
        """() => {
          const input = Array.from(document.querySelectorAll('input'))
            .find((item) => /^\\d{4}-\\d{2}-\\d{2}/.test(item.value || ''));
          return input ? input.value : '';
        }"""
    )
    if format_date(start) not in actual or format_date(end) not in actual:
        raise RuntimeError(f"Douyin date range was not applied. Expected {format_date(start)} to {format_date(end)}, got {actual}")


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


def _confirm_export(page: Page) -> tuple[str, str, list[dict]]:
    async_responses: list[dict] = []
    list_records: list[dict] = []

    def capture_response(response) -> None:
        try:
            if DOUYIN_ASYNC_DOWNLOAD_MARKER in response.url:
                async_responses.append(response.json())
            elif DOUYIN_DOWNLOAD_LIST_MARKER in response.url:
                list_records[:] = list(response.json().get("download_infos") or [])
        except Exception:
            return

    page.on("response", capture_response)
    _click_douyin_text(page, "确定", timeout_seconds=10)
    notice_clicked = False
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline and not async_responses:
        if not notice_clicked:
            notice_clicked = bool(
                page.evaluate(
                    """(text) => {
                      const candidates = Array.from(document.querySelectorAll('button, a, span, div'))
                        .filter((el) => (el.innerText || '').replace(/\\s+/g, ' ').trim() === text)
                        .filter((el) => {
                          const rect = el.getBoundingClientRect();
                          const style = window.getComputedStyle(el);
                          return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
                        });
                      const target = candidates[candidates.length - 1];
                      if (!target) return false;
                      target.click();
                      return true;
                    }""",
                    "我知道了",
                )
            )
        page.wait_for_timeout(500)
    page.wait_for_timeout(3_000)
    if not async_responses:
        raise RuntimeError("Douyin export did not start; download_bill_async response was not observed.")
    data = async_responses[-1].get("data") or {}
    download_id = str(data.get("download_id") or "")
    file_name = str(data.get("file_name") or "")
    if not download_id or not file_name:
        raise RuntimeError(f"Douyin export response did not include download_id/file_name: {async_responses[-1]}")
    return download_id, file_name, list_records


def _open_douyin_export_records(page: Page) -> None:
    page.bring_to_front()
    for _attempt in range(2):
        page.goto(DOUYIN_EXPORT_RECORDS_URL, wait_until="domcontentloaded", timeout=60_000)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            _remove_douyin_skeleton(page)
            observed = page.evaluate(
                """(marker) => performance.getEntriesByType('resource')
                  .some((entry) => entry.name.includes(marker))""",
                DOUYIN_DOWNLOAD_LIST_MARKER,
            )
            if observed:
                return
            page.wait_for_timeout(1_000)


def _fetch_douyin_download_records(page: Page) -> list[dict]:
    list_url = page.evaluate(
        """(marker) => {
          const entries = performance.getEntriesByType('resource')
            .map((entry) => entry.name)
            .filter((name) => name.includes(marker));
          return entries[entries.length - 1] || '';
        }""",
        DOUYIN_DOWNLOAD_LIST_MARKER,
    )
    if not list_url:
        _open_douyin_export_records(page)
        list_url = page.evaluate(
            """(marker) => {
              const entries = performance.getEntriesByType('resource')
                .map((entry) => entry.name)
                .filter((name) => name.includes(marker));
              return entries[entries.length - 1] || '';
            }""",
            DOUYIN_DOWNLOAD_LIST_MARKER,
        )
    if not list_url:
        raise RuntimeError("Douyin download/list URL was not observed on the export records page.")
    payload = page.evaluate(
        """async (url) => {
          const response = await fetch(url, { credentials: 'include' });
          if (!response.ok) throw new Error(`download/list failed with HTTP ${response.status}`);
          return await response.json();
        }""",
        list_url,
    )
    return list(payload.get("download_infos") or [])


def _wait_for_douyin_download_record(
    page: Page,
    download_id: str,
    file_name: str,
    initial_records: list[dict],
    timeout_seconds: int,
) -> dict:
    deadline = time.monotonic() + timeout_seconds
    last_records: list[dict] = list(initial_records)
    if not last_records:
        _open_douyin_export_records(page)
    while time.monotonic() < deadline:
        if not last_records:
            last_records = _fetch_douyin_download_records(page)
        record = _douyin_matching_ready_record(last_records, file_name, download_id)
        if record:
            return record
        failed = [
            item
            for item in last_records
            if str(item.get("download_id")) == str(download_id) and _douyin_record_failed(item)
        ]
        if failed:
            raise RuntimeError(f"Douyin export task failed according to export records: {failed[0]}")
        page.wait_for_timeout(5_000)
        last_records = _fetch_douyin_download_records(page)
    raise TimeoutError(f"Timed out waiting for Douyin export URL. Recent records: {last_records[:3]}")


def export_douyin(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> ExportedFile:
    task = submit_douyin_export(page, paths, start, end, timeout_seconds)
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        result = task.collect()
        if result:
            return result
        page.wait_for_timeout(5_000)
    raise TimeoutError("Timed out waiting for Douyin export task.")


def submit_douyin_export(page: Page, paths: DeliveryPaths, start: date, end: date, timeout_seconds: int) -> PendingExport:
    platform_dir = paths.staging_dir / "douyin"
    set_chrome_download_dir(page, platform_dir)
    page.goto(DOUYIN_URL, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_timeout(8_000)
    _remove_douyin_skeleton(page)
    require_not_login_page(page)

    _click_douyin_text(page, "日汇总", timeout_seconds=30)
    _set_week_range(page, start, end)
    try:
        _click_douyin_text(page, "查询", timeout_seconds=10)
        page.wait_for_timeout(2_000)
    except Exception:
        pass

    _click_douyin_text(page, "导出账单", timeout_seconds=15)
    _ensure_export_options(page)
    download_id, file_name, initial_records = _confirm_export(page)
    last_records: list[dict] = list(initial_records)

    def collect() -> ExportedFile | None:
        nonlocal last_records
        page.bring_to_front()
        if not last_records:
            _open_douyin_export_records(page)
            last_records = _fetch_douyin_download_records(page)
        record = _douyin_matching_ready_record(last_records, file_name, download_id)
        if record:
            download_url = _douyin_record_download_url(record)
            if not download_url:
                raise RuntimeError(f"Douyin export record did not include a download URL: {record}")
            raw = download_url_to_file(download_url, platform_dir / f"douyin_raw_{compact_date(end)}.xlsx", timeout_seconds)
            final = copy_verified_file(raw, paths.final_file("douyin", ".xlsx"))
            return ExportedFile("douyin", raw, final, {"download_id": download_id, "file_name": file_name})
        failed = [
            item
            for item in last_records
            if str(item.get("download_id")) == str(download_id) and _douyin_record_failed(item)
        ]
        if failed:
            raise RuntimeError(f"Douyin export task failed according to export records: {failed[0]}")
        last_records = _fetch_douyin_download_records(page)
        return None

    return PendingExport(platform="douyin", page=page, collect=collect)
