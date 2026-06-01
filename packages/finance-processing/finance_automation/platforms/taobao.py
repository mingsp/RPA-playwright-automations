from __future__ import annotations

import time
import json
from datetime import date, datetime, time as datetime_time, timedelta, timezone
from typing import Any
from urllib.parse import parse_qs

from playwright.sync_api import Page

from ..dates import compact_date
from ..downloads import TEMP_DOWNLOAD_SUFFIXES, move_to_staging, new_download_candidates, snapshot_files, validate_download
from ..paths import DeliveryPaths
from ..ui import (
    click_button,
    click_text,
    format_date,
    goto_with_retries,
    press_escape,
    set_chrome_download_dir,
    wait_for_manual_login,
)
from ..workbooks import (
    TAOBAO_BILL_DATE_COLUMNS,
    TAOBAO_REQUIRED_SHEETS,
    keep_only_sheets,
    validate_min_sheet_rows,
    validate_required_date_columns,
)
from .models import ExportedFile, PendingExport


TAOBAO_URL = "https://nr.ele.me/app/eleme-nr-bfe-newretail/common-next#/pc/storeBillsPc/exportSupplier"
TAOBAO_EXPORT_API_MARKER = "supplysettleexport"
CHINA_TIMEZONE = timezone(timedelta(hours=8))
TAOBAO_ALL_STORE_MIN_ROWS = {
    "全部账单汇总": 100,
    "销售账单汇总": 100,
    "销售账单明细": 10_000,
}


def _settlement_frame(page: Any, timeout_seconds: int = 30) -> Any:
    if not hasattr(page, "frames") and hasattr(page, "url"):
        return page
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        for frame in page.frames:
            if "eb_settlement_bill" in frame.url:
                return frame
        page.wait_for_timeout(500)
    frame_urls = [frame.url for frame in page.frames]
    raise RuntimeError(f"Taobao settlement bill iframe not found. Frames: {frame_urls}")


def _set_week_range(shell_page: Page, bill_frame: Any, start: date, end: date) -> None:
    _wait_for_taobao_bill_form_ready(shell_page, bill_frame)
    _wait_for_taobao_date_inputs(shell_page, bill_frame)
    last_error: Exception | None = None
    for _attempt in range(3):
        try:
            _select_taobao_date_range(shell_page, bill_frame, start, end)
            press_escape(shell_page)
            shell_page.wait_for_timeout(1_000)
            _verify_taobao_date_range(shell_page, bill_frame, start, end)
            return
        except Exception as exc:
            last_error = exc
            press_escape(shell_page)
            try:
                _type_taobao_date_range(shell_page, bill_frame, start, end)
                press_escape(shell_page)
                shell_page.wait_for_timeout(1_000)
                _verify_taobao_date_range(shell_page, bill_frame, start, end)
                return
            except Exception as fallback_exc:
                last_error = fallback_exc
            shell_page.wait_for_timeout(1_500)
    if last_error:
        raise last_error


def _wait_for_taobao_date_inputs(shell_page: Page, bill_frame: Any, timeout_seconds: int = 20) -> None:
    if not hasattr(bill_frame, "evaluate"):
        return
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        values = _taobao_date_values(bill_frame)
        if len(values) >= 2 and all(values[:2]):
            return
        shell_page.wait_for_timeout(500)
    raise RuntimeError("Taobao date range inputs were not ready.")


def _select_taobao_date_range(shell_page: Page, bill_frame: Any, start: date, end: date) -> None:
    _focus_taobao_date_input(shell_page, bill_frame, "开始日期")
    shell_page.wait_for_timeout(500)
    for index, value in enumerate((start, end)):
        _click_taobao_date_cell(bill_frame, format_date(value))
        _wait_for_taobao_date_value(shell_page, bill_frame, index, format_date(value))


def _type_taobao_date_range(shell_page: Page, bill_frame: Any, start: date, end: date) -> None:
    _focus_taobao_date_input(shell_page, bill_frame, "开始日期")
    shell_page.keyboard.press("Control+A")
    shell_page.keyboard.type(format_date(start))
    shell_page.wait_for_timeout(300)
    _focus_taobao_date_input(shell_page, bill_frame, "结束日期")
    shell_page.keyboard.press("Control+A")
    shell_page.keyboard.type(format_date(end))
    shell_page.keyboard.press("Enter")


def _focus_taobao_date_input(shell_page: Page, bill_frame: Any, placeholder: str) -> None:
    if hasattr(bill_frame, "evaluate"):
        clicked = bill_frame.evaluate(
            r"""(placeholder) => {
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const input = Array.from(document.querySelectorAll(`input[placeholder="${placeholder}"]`)).find(isVisible);
              if (!input) return false;
              input.scrollIntoView({ block: 'center', inline: 'center' });
              input.focus();
              input.click();
              return true;
            }""",
            placeholder,
        )
        if clicked:
            shell_page.wait_for_timeout(200)
            return
    bill_frame.locator(f'input[placeholder="{placeholder}"]').first.click(timeout=10_000)
    shell_page.wait_for_timeout(200)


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
            r"""() => {
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const exactInputs = Array.from(document.querySelectorAll('input[placeholder="开始日期"], input[placeholder="结束日期"]')).filter(isVisible);
              if (exactInputs.length >= 2) {
                return exactInputs.map((input) => input.value);
              }
              return Array.from(document.querySelectorAll('input'))
                .filter((input) => input.placeholder.includes('日期'))
                .filter(isVisible)
                .map((input) => input.value);
            }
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
        expected_payload = json.dumps(expected)
        if index == 0:
            value_matches = bill_frame.evaluate(
                f"""(() => {{
                  const expected = {expected_payload};
                  const startInput = document.querySelector('input[placeholder=\"开始日期\"]');
                  return startInput ? startInput.value === expected : false;
                }})()""",
            )
        else:
            value_matches = bill_frame.evaluate(
                f"""(() => {{
                  const expected = {expected_payload};
                  const endInput = document.querySelector('input[placeholder=\"结束日期\"]');
                  return endInput ? endInput.value === expected : false;
                }})()""",
            )
        if value_matches:
            return
        shell_page.wait_for_timeout(300)
    raise RuntimeError(f"Taobao date input {index} was not applied. Expected {expected}, got {last_values}")


def _verify_taobao_date_range(shell_page: Page, bill_frame: Any, start: date, end: date) -> None:
    if not hasattr(bill_frame, "evaluate"):
        return
    expected_start = format_date(start)
    expected_end = format_date(end)
    _wait_for_taobao_date_value(shell_page, bill_frame, 0, expected_start)
    _wait_for_taobao_date_value(shell_page, bill_frame, 1, expected_end)


def _select_all_store_and_city(shell_page: Page, bill_frame: Any) -> None:
    bill_frame.get_by_text("门店名称", exact=False).first.wait_for(timeout=10_000)
    for _attempt in range(3):
        if not _open_taobao_store_filter(bill_frame):
            shell_page.wait_for_timeout(500)
            continue
        shell_page.wait_for_timeout(800)
        if _select_taobao_store_all_in_dropdown(shell_page, bill_frame):
            if _wait_for_taobao_all_store(shell_page, bill_frame):
                press_escape(shell_page)
                return
        press_escape(shell_page)
        shell_page.wait_for_timeout(800)
    current = _taobao_store_filter_text(bill_frame)
    raise RuntimeError(f"Taobao store filter was not set to 全部. Current value: {current}")


def _open_taobao_store_filter(bill_frame: Any) -> bool:
    locator_candidates = [
        "#sales .filter-bar-row >> nth=1 >> .ant-select-selector",
        "#sales .filter-bar-row >> nth=1 >> .ant-select",
        ".filter-bar-row >> nth=1 >> .ant-select-selector",
        ".filter-bar-row >> nth=1 >> .ant-select",
    ]
    for selector in locator_candidates:
        try:
            target = bill_frame.locator(selector).first
            target.wait_for(state="visible", timeout=3_000)
            target.click(timeout=5_000)
            return True
        except Exception:
            continue
    if hasattr(bill_frame, "evaluate"):
        clicked = bill_frame.evaluate(
            r"""() => {
              const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const fireClick = (el) => {
                el.scrollIntoView({ block: 'center', inline: 'center' });
                for (const type of ['mousedown', 'mouseup', 'click']) {
                  el.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, view: window }));
                }
              };
              const rows = Array.from(document.querySelectorAll('#sales .filter-bar-row, .filter-bar-row')).filter(isVisible);
              const storeRow = rows.find((row) => normalize(row.innerText).includes('门店名称')) || rows[1];
              if (!storeRow) return false;
              const candidates = Array.from(storeRow.querySelectorAll('.ant-select-selector, .ant-select-selection-item, .ant-select'))
                .filter(isVisible);
              const target = candidates.find((el) => normalize(el.innerText).includes('店') || normalize(el.innerText).includes('全部')) || candidates[0];
              if (!target) return false;
              fireClick(target);
              return true;
            }""",
        )
        if clicked:
            return True
    try:
        bill_frame.get_by_text("门店名称", exact=False).first.click(timeout=8_000)
        return True
    except Exception:
        return False


def _select_taobao_store_all_in_dropdown(shell_page: Page, bill_frame: Any) -> bool:
    try:
        option = bill_frame.locator(
            ".ant-select-dropdown:not(.ant-select-dropdown-hidden) .ant-select-item-option[title='全部']"
        ).first
        option.wait_for(state="visible", timeout=5_000)
        option.click(timeout=5_000)
        return True
    except Exception:
        pass
    try:
        dropdown = bill_frame.locator(".ant-select-dropdown:not(.ant-select-dropdown-hidden)").first
        dropdown.wait_for(state="visible", timeout=3_000)
        dropdown.get_by_text("全部", exact=True).first.click(timeout=5_000)
        return True
    except Exception:
        pass
    selected = False
    if hasattr(bill_frame, "evaluate"):
        selected = bool(
            bill_frame.evaluate(
                r"""() => {
                  const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
                  const isVisible = (el) => {
                    const rect = el.getBoundingClientRect();
                    const style = window.getComputedStyle(el);
                    return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
                  };
                  const dropdowns = Array.from(document.querySelectorAll('.ant-select-dropdown'));
                  const visibleDropdown = dropdowns.find((node) => isVisible(node) && !!node.querySelector('.ant-select-item'));
                  if (!visibleDropdown) return false;
                  const dropdown = visibleDropdown;
                  const options = Array.from(dropdown.querySelectorAll('.ant-select-item-option[title="全部"], .ant-select-item-option-content, li, div'))
                    .filter((node) => normalize(node.innerText) === '全部');
                  for (const option of options) {
                    option.scrollIntoView({ block: 'center' });
                    option.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true, view: window }));
                    option.dispatchEvent(new MouseEvent('mouseup', { bubbles: true, cancelable: true, view: window }));
                    option.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
                    return true;
                  }
                  return false;
                }""",
            )
        )
    if not selected:
        shell_page.wait_for_timeout(300)
        try:
            click_text(bill_frame, "全部", timeout=4_000)
            return True
        except Exception:
            return False
    return True


def _wait_for_taobao_all_store(shell_page: Page, bill_frame: Any, timeout_seconds: int = 5) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if _taobao_store_filter_cleared(bill_frame):
            return True
        shell_page.wait_for_timeout(300)
    return False


def _clear_taobao_store_filter(shell_page: Page, bill_frame: Any) -> None:
    if not hasattr(bill_frame, "evaluate"):
        return
    if not _open_taobao_store_filter(bill_frame):
        raise RuntimeError("Taobao store filter could not be opened for reset.")
    _select_taobao_store_all_in_dropdown(shell_page, bill_frame)
    shell_page.wait_for_timeout(500)
    if _taobao_store_filter_cleared(bill_frame):
        return
    raise RuntimeError("Taobao store filter was not switched to 全部.")


def _taobao_store_filter_text(bill_frame: Any) -> str:
    if not hasattr(bill_frame, "evaluate"):
        return ""
    return str(
        bill_frame.evaluate(
            r"""() => {
              const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const rows = Array.from(document.querySelectorAll('#sales .filter-bar-row, .filter-bar-row')).filter(isVisible);
              const storeRow = rows.find((row) => normalize(row.innerText).includes('门店名称')) || rows[1];
              if (!storeRow) return '';
              const selected = Array.from(storeRow.querySelectorAll('.ant-select-selection-item, .ant-select-selector, .ant-select'))
                .filter(isVisible)
                .map((el) => normalize(el.innerText || el.value))
                .find(Boolean);
              return selected || '';
            }"""
        )
    )


def _taobao_store_filter_cleared(bill_frame: Any) -> bool:
    text = _taobao_store_filter_text(bill_frame)
    return "全部" in str(text)


def _open_export_records(page: Page) -> None:
    frame = _settlement_frame(page, timeout_seconds=10)
    for _ in range(5):
        try:
            click_button(frame, "查看导出文件", timeout=3_000)
            page.wait_for_timeout(1_500)
            frame = _settlement_frame(page, timeout_seconds=10)
            if _is_taobao_in_export_records_view(frame):
                return
        except Exception:
            pass
        if _click_text_in_frame(frame, "查看导出文件"):
            page.wait_for_timeout(1_500)
            frame = _settlement_frame(page, timeout_seconds=10)
            if _is_taobao_in_export_records_view(frame):
                return
            continue
        if _click_text_in_frame(frame, "下载中心"):
            page.wait_for_timeout(1_500)
            frame = _settlement_frame(page, timeout_seconds=10)
            if _is_taobao_in_export_records_view(frame):
                return
            continue
        if _is_taobao_in_export_records_view(frame):
            return
        page.wait_for_timeout(1_500)
        frame = _settlement_frame(page, timeout_seconds=10)
    raise RuntimeError("Taobao export records view was not opened.")


def _is_taobao_in_export_records_view(bill_frame: Any) -> bool:
    if not hasattr(bill_frame, "evaluate"):
        return False
    return bool(
        bill_frame.evaluate(
            r"""() => {
              const normalize = (value) => (value || '').replace(/\\s+/g, ' ').trim();
              const body = normalize(document.body ? document.body.innerText : '');
              const hasRefresh = body.includes('刷新页面');
              const hasExportTaskStatus = body.includes('文件生成中') || body.includes('文件生成失败') || body.includes('生成中');
              const rows = Array.from(document.querySelectorAll('.ant-table-body table tbody tr:not([aria-hidden]), .ant-table-tbody tr:not([aria-hidden]), tbody tr:not([aria-hidden])'));
              const hasRecordRow = rows.some((row) => {
                const cells = Array.from(row.querySelectorAll('td')).map((cell) => normalize(cell.innerText));
                return cells.length >= 7 && /\d{4}-\d{2}-\d{2}\s*~\s*\d{4}-\d{2}-\d{2}/.test(cells[3] || '');
              });
              return hasRefresh || hasExportTaskStatus || hasRecordRow;
            }"""
        )
    )


def _click_text_in_frame(bill_frame: Any, text: str) -> bool:
    return bool(
        bill_frame.evaluate(
            """(needle) => {
              const normalize = (value) => (value || '').replace(/\\s+/g, ' ').trim();
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const exactButtons = Array.from(document.querySelectorAll('button, a'))
                .filter((el) => isVisible(el) && normalize(el.innerText) === needle);
              if (exactButtons.length) {
                exactButtons[0].click();
                return true;
              }
              const exactSpans = Array.from(document.querySelectorAll('span'))
                .filter((el) => isVisible(el) && normalize(el.innerText) === needle);
              if (exactSpans.length) {
                const button = exactSpans[0].closest('button, a');
                (button || exactSpans[0]).click();
                return true;
              }
              const partialButtons = Array.from(document.querySelectorAll('button, a'))
                .filter((el) => isVisible(el) && normalize(el.innerText).includes(needle));
              if (partialButtons.length) {
                partialButtons[0].click();
                return true;
              }
              return false;
            }""",
            text,
        )
    )


def _taobao_export_expected_milliseconds(start: date, end: date) -> tuple[int, int]:
    begin = datetime.combine(start, datetime_time.min, tzinfo=CHINA_TIMEZONE)
    finish = datetime.combine(end, datetime_time(23, 59, 59, 999000), tzinfo=CHINA_TIMEZONE)
    return int(begin.timestamp() * 1000), int(finish.timestamp() * 1000)


def _taobao_export_payload_milliseconds(post_data: str | None) -> tuple[int, int]:
    payload = parse_qs(post_data or "").get("data", [""])[0]
    if not payload:
        raise RuntimeError("Taobao export request did not include data payload.")
    data = json.loads(payload)
    return int(data["beginDate"]), int(data["endDate"])


def _validate_taobao_export_request_dates(post_data: str | None, start: date, end: date) -> None:
    actual = _taobao_export_payload_milliseconds(post_data)
    expected = _taobao_export_expected_milliseconds(start, end)
    if actual != expected:
        raise RuntimeError(
            "Taobao export request date mismatch. "
            f"Expected {format_date(start)} to {format_date(end)}, got milliseconds {actual}."
        )


def _click_taobao_export_all_with_date_guard(page: Page, bill_frame: Any, start: date, end: date) -> None:
    route_pattern = "**/*"
    state: dict[str, Any] = {"seen": False, "error": None}

    def guard(route, request) -> None:
        request_url = request.url.lower()
        is_export_request = TAOBAO_EXPORT_API_MARKER in request_url or (
            "settlesurbillservice" in request_url and "export" in request_url
        )
        if is_export_request:
            state["seen"] = True
            try:
                _validate_taobao_export_request_dates(request.post_data, start, end)
            except Exception as exc:
                state["error"] = exc
                route.abort()
                return
        route.continue_()

    page.route(route_pattern, guard)
    try:
        click_button(bill_frame, "导出全部账单", timeout=15_000)
        page.wait_for_timeout(8_000)
    finally:
        page.unroute(route_pattern, guard)
    if state["error"]:
        raise RuntimeError(str(state["error"]))
    if not state["seen"]:
        raise RuntimeError("Taobao export request was not observed after clicking 导出全部账单.")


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
    before = snapshot_files(platform_dir)

    date_keyword = f"{format_date(start)}"
    end_keyword = f"{format_date(end)}"
    state: dict[str, Any] = {
        "download_clicked": False,
        "last_size": {},
        "stable_count": {},
        "poll_count": 0,
        "records_opened": True,
        "open_attempts": 0,
    }

    bill_frame = _prepare_taobao_export_form(page, start, end)
    _click_taobao_export_all_with_date_guard(page, bill_frame, start, end)
    _open_export_records(page)
    bill_frame = _settlement_frame(page, timeout_seconds=10)

    def collect() -> ExportedFile | None:
        nonlocal bill_frame
        page.bring_to_front()
        bill_frame = _settlement_frame(page, timeout_seconds=10)
        if not state["download_clicked"]:
            if not state["records_opened"]:
                state["open_attempts"] += 1
                if state["open_attempts"] > 3:
                    raise RuntimeError("Taobao export records page was not reachable after multiple attempts.")
                try:
                    _open_export_records(page)
                    bill_frame = _settlement_frame(page, timeout_seconds=10)
                    state["records_opened"] = True
                except Exception as exc:
                    if "Taobao export records view was not opened." in str(exc) and not state["records_opened"]:
                        page.wait_for_timeout(2_000)
                        return None
                    raise
            set_chrome_download_dir(page, platform_dir)
            status = _click_ready_taobao_download(
                bill_frame,
                date_keyword,
                end_keyword,
            )
            if status == "clicked":
                state["download_clicked"] = True
                state["poll_count"] = 0
                bill_frame = _settlement_frame(page, timeout_seconds=10)
            elif status in {"not_found", "not_ready"}:
                state["poll_count"] += 1
                if state["poll_count"] >= 2:
                    _refresh_taobao_export_records(page, bill_frame)
                    state["poll_count"] = 0
                return None
            elif status == "pending":
                state["poll_count"] += 1
                if state["poll_count"] >= 2:
                    _refresh_taobao_export_records(page, bill_frame)
                    state["poll_count"] = 0
                return None
            elif status == "records_not_ready":
                state["poll_count"] += 1
                if state["poll_count"] >= 2:
                    _refresh_taobao_export_records(page, bill_frame)
                    state["poll_count"] = 0
                return None
            elif status == "failed":
                raise RuntimeError("Taobao export task failed according to export records.")
            else:
                state["poll_count"] += 1
                if state["poll_count"] >= 2:
                    _refresh_taobao_export_records(page, bill_frame)
                    state["poll_count"] = 0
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
        row_count_validation = validate_min_sheet_rows(final, TAOBAO_ALL_STORE_MIN_ROWS)
        return ExportedFile(
            "taobao",
            raw,
            final,
            {
                "kept_sheets": list(TAOBAO_REQUIRED_SHEETS),
                "bill_date_validation": bill_date_validation,
                "row_count_validation": row_count_validation,
            },
        )

    return PendingExport(platform="taobao", page=page, collect=collect)


def _open_taobao_settlement_page(page: Page) -> Any:
    goto_with_retries(page, TAOBAO_URL, "淘宝闪购")
    page.wait_for_timeout(12_000)
    wait_for_manual_login(
        page,
        "淘宝闪购",
        lambda: any("eb_settlement_bill" in frame.url for frame in page.frames),
    )
    bill_frame = _settlement_frame(page)
    _wait_for_taobao_bill_form_ready(page, bill_frame)
    return bill_frame


def _wait_for_taobao_bill_form_ready(shell_page: Page, bill_frame: Any, timeout_seconds: int = 120) -> None:
    if not hasattr(bill_frame, "evaluate"):
        bill_frame.get_by_text("账单时间", exact=False).first.wait_for(
            state="visible",
            timeout=timeout_seconds * 1000,
        )
        return

    deadline = time.monotonic() + timeout_seconds
    last_info: dict[str, Any] = {}
    while time.monotonic() < deadline:
        info = _taobao_bill_form_info(bill_frame)
        if not isinstance(info, dict):
            return
        last_info = info
        if info.get("ready"):
            return
        if info.get("in_export_records"):
            _navigate_taobao_bill_form(bill_frame)
        shell_page.wait_for_timeout(1_000)

    href = last_info.get("href", "")
    text_head = last_info.get("text_head", "")
    raise RuntimeError(f"Taobao bill form did not render. Frame URL: {href}. Text head: {text_head}")


def _taobao_bill_form_info(bill_frame: Any) -> dict[str, Any]:
    result = bill_frame.evaluate(
        r"""() => {
          const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
          const text = normalize(document.body ? document.body.innerText : '');
          const dateInputs = Array.from(document.querySelectorAll('input'))
            .filter((input) => ['开始日期', '结束日期'].includes(input.getAttribute('placeholder') || ''));
          const ready = text.includes('账单时间')
            && text.includes('搜索')
            && text.includes('导出全部账单')
            && dateInputs.length >= 2;
          return {
            href: location.href,
            hash: location.hash,
            ready,
            in_export_records: location.hash.includes('billQuery-download') || text.includes('刷新页面'),
            text_head: text.slice(0, 240),
          };
        }"""
    )
    return result if isinstance(result, dict) else {"ready": True}


def _navigate_taobao_bill_form(bill_frame: Any) -> None:
    bill_frame.evaluate(
        r"""() => {
          if (location.hash.includes('billQuery-download')) {
            location.hash = '#/billV3';
          }
        }"""
    )


def _prepare_taobao_export_form(page: Page, start: date, end: date) -> Any:
    bill_frame = _open_taobao_settlement_page(page)
    _set_week_range(page, bill_frame, start, end)
    _select_all_store_and_city(page, bill_frame)
    click_button(bill_frame, "搜索", timeout=10_000)
    page.wait_for_timeout(2_000)
    return bill_frame


def _inspect_existing_taobao_export(page: Page, date_keyword: str, end_keyword: str) -> str:
    _open_taobao_settlement_page(page)
    _open_export_records(page)
    bill_frame = _settlement_frame(page, timeout_seconds=10)
    last_status = "not_found"
    for attempt in range(3):
        status = _click_ready_taobao_download(
            bill_frame,
            date_keyword,
            end_keyword,
            click_download=False,
        )
        if status != "not_found":
            return status
        last_status = status
        if attempt < 2:
            _refresh_taobao_export_records(page, bill_frame)
            bill_frame = _settlement_frame(page, timeout_seconds=10)
    return last_status


def _click_ready_taobao_download(
    bill_frame: Any,
    date_keyword: str,
    end_keyword: str,
    click_download: bool = True,
) -> str:
    return str(
        bill_frame.evaluate(
            """({ start, end, clickDownload }) => {
              const normalize = (value) => (value || '').replace(/\\s+/g, ' ').trim();
              const isRow = (el) => {
                if (!el) return false;
                if (el.tagName !== 'TR' && !el.matches?.('.ant-table-row, .arco-table-tr')) return false;
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const rowNodes = Array.from(document.querySelectorAll('.ant-table-body tr, .ant-table-tbody tr, .arco-table-tr, [role="row"]')).filter(isRow);
              const exactRange = normalize(`${start} ~ ${end}`);
              const exactRangeNoSpace = normalize(`${start}~${end}`);
              const targetRows = rowNodes.filter((row) => {
                if (row.getAttribute('aria-hidden') === 'true') {
                  return false;
                }
                const cells = Array.from(row.querySelectorAll('td')).map((cell) => normalize(cell.innerText));
                const dateCandidates = [cells[1], cells[3], ...cells].map((cell) => normalize(cell || ''));
                return dateCandidates.some((dateCell) => dateCell === exactRange || dateCell === exactRangeNoSpace);
              });
              if (!targetRows.length) {
                return 'not_found';
              }
              for (const row of targetRows) {
                const cells = Array.from(row.querySelectorAll('td'));
                const statusCell = cells[6] || cells[cells.length - 1];
                if (!statusCell) continue;
                const downloadActions = Array.from(statusCell.querySelectorAll('a')).filter((el) => normalize(el.innerText) === '下载');
                if (downloadActions.length) {
                  const action = downloadActions[downloadActions.length - 1];
                  if (!clickDownload) {
                    return 'ready';
                  }
                  action.click();
                  return 'clicked';
                }
              }
              let sawFailed = false;
              let sawUnknownStatus = false;
              for (const row of targetRows) {
                const cells = Array.from(row.querySelectorAll('td'));
                const statusCell = cells[6] || cells[cells.length - 1];
                if (!statusCell) {
                  sawUnknownStatus = true;
                  continue;
                }
                const rowStatus = normalize(row.innerText);
                const status = normalize(statusCell.innerText);
                const pendingActions = Array.from(statusCell.querySelectorAll('span'))
                  .filter((el) => normalize(el.innerText) === '下载');
                if (
                  pendingActions.length
                  || rowStatus.includes('文件生成中')
                  || rowStatus.includes('下载中')
                  || rowStatus.includes('生成中')
                  || rowStatus.includes('处理中')
                ) {
                  return 'pending';
                }
                if (rowStatus.includes('文件生成失败') || rowStatus.includes('生成失败')) {
                  sawFailed = true;
                  continue;
                }
                if (status !== '') {
                  sawUnknownStatus = true;
                }
              }
              if (sawUnknownStatus) {
                return 'records_not_ready';
              }
              if (sawFailed) {
                return 'failed';
              }
              return 'not_ready';
            }""",
            {"start": date_keyword, "end": end_keyword, "clickDownload": click_download},
        )
    )


def _refresh_taobao_export_records(page: Page, bill_frame: Any) -> None:
    try:
        if _click_text_in_frame(bill_frame, "刷新页面"):
            page.wait_for_timeout(1_000)
            return
    except Exception:
        pass
    try:
        click_button(bill_frame, "刷新", timeout=3_000)
        page.wait_for_timeout(1_000)
    except Exception:
        page.wait_for_timeout(1_000)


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
