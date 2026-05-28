from __future__ import annotations

import os
import time
from datetime import date
from pathlib import Path
from typing import Callable, Iterable

from playwright.sync_api import Browser, BrowserContext, Page, TimeoutError as PlaywrightTimeoutError

from .downloads import snapshot_files, wait_for_new_download


LOGIN_SECONDARY_TOKENS = ("验证码", "扫码登录", "密码")
DEFAULT_LOGIN_WAIT_SECONDS = 900
DEFAULT_NAVIGATION_ATTEMPTS = 3
DEFAULT_NAVIGATION_TIMEOUT_MS = 120_000
DEFAULT_NAVIGATION_RETRY_DELAY_MS = 5_000


def browser_context(browser: Browser) -> BrowserContext:
    return browser.contexts[0] if browser.contexts else browser.new_context()


def page_for(context: BrowserContext, url_hint: str | None = None) -> Page:
    if url_hint:
        for page in context.pages:
            if url_hint in page.url:
                return page
    return context.pages[0] if context.pages else context.new_page()


def set_chrome_download_dir(page: Page, download_dir: Path) -> None:
    download_dir.mkdir(parents=True, exist_ok=True)
    session = page.context.new_cdp_session(page)
    session.send("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": str(download_dir)})


def goto_with_retries(
    page: Page,
    url: str,
    platform_name: str,
    *,
    wait_until: str = "domcontentloaded",
    timeout: int = DEFAULT_NAVIGATION_TIMEOUT_MS,
    attempts: int = DEFAULT_NAVIGATION_ATTEMPTS,
    retry_delay_ms: int = DEFAULT_NAVIGATION_RETRY_DELAY_MS,
) -> None:
    errors: list[str] = []
    for attempt in range(1, max(1, attempts) + 1):
        try:
            page.goto(url, wait_until=wait_until, timeout=timeout)
            return
        except Exception as exc:
            errors.append(f"第 {attempt} 次: {exc}")
            if attempt >= max(1, attempts):
                break
            page.wait_for_timeout(retry_delay_ms)
    detail = "\n".join(errors)
    raise RuntimeError(f"{platform_name} 页面进入失败，已重试 {max(1, attempts)} 次。\n{detail}")


def require_not_login_page(page: Page) -> None:
    text = page.locator("body").inner_text(timeout=30_000)
    login_like = "登录" in text and any(token in text for token in LOGIN_SECONDARY_TOKENS)
    if login_like and "导出" not in text:
        raise RuntimeError(f"Current page appears to require login or captcha: {page.url}")


def wait_for_manual_login(
    page: Page,
    platform_name: str,
    ready: Callable[[], bool],
    *,
    timeout_seconds: int | None = None,
    poll_interval_seconds: int = 3,
) -> None:
    timeout = timeout_seconds if timeout_seconds is not None else _login_wait_seconds()
    deadline = time.monotonic() + timeout
    last_error = ""
    while time.monotonic() <= deadline:
        try:
            if ready():
                return
        except Exception as exc:
            last_error = str(exc)
        page.wait_for_timeout(max(0, poll_interval_seconds * 1000))
    detail = f" Last readiness error: {last_error}" if last_error else ""
    raise RuntimeError(f"{platform_name} 登录未在 {timeout} 秒内完成，请在自动化浏览器中完成登录后重新运行。{detail}")


def _login_wait_seconds() -> int:
    raw = os.environ.get("SPANAI_LOGIN_WAIT_SECONDS")
    if not raw:
        return DEFAULT_LOGIN_WAIT_SECONDS
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_LOGIN_WAIT_SECONDS


def first_visible_text(page: Page, text: str, timeout: int = 10_000):
    locator = page.get_by_text(text, exact=False)
    locator.first.wait_for(state="visible", timeout=timeout)
    for item in locator.all():
        if item.is_visible():
            return item
    raise RuntimeError(f"Visible text not found: {text}")


def click_text(page: Page, text: str, timeout: int = 10_000) -> None:
    first_visible_text(page, text, timeout=timeout).click()


def click_button(page: Page, name: str, timeout: int = 10_000) -> None:
    button = page.get_by_role("button", name=name)
    button.first.wait_for(state="visible", timeout=timeout)
    for item in button.all():
        if item.is_visible() and item.is_enabled():
            item.click()
            return
    raise RuntimeError(f"Visible enabled button not found: {name}")


def set_input_value_by_index(page: Page, index: int, value: str) -> None:
    inputs = page.locator("input").all()
    visible_inputs = [item for item in inputs if item.is_visible()]
    if index >= len(visible_inputs):
        raise RuntimeError(f"Visible input index {index} not found; only {len(visible_inputs)} visible inputs")
    visible_inputs[index].click()
    page.keyboard.press("Control+A")
    page.keyboard.type(value)


def dispatch_input_value(page: Page, selector: str, value: str) -> None:
    page.locator(selector).first.evaluate(
        """(input, value) => {
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
            setter.call(input, value);
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
        }""",
        value,
    )


def set_visible_input_values(page: Page, values: list[str], *, prefer_date_inputs: bool = True) -> None:
    changed = page.evaluate(
        """({ values, preferDateInputs }) => {
          const isVisible = (el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
          };
          const looksLikeDate = (el) => {
            const text = `${el.placeholder || ''} ${el.value || ''} ${el.getAttribute('aria-label') || ''}`;
            return /日期|时间|date|yyyy|YYYY|\\d{4}-\\d{2}/.test(text);
          };
          let inputs = Array.from(document.querySelectorAll('input')).filter((el) => isVisible(el) && !el.disabled);
          if (preferDateInputs) {
            const dateInputs = inputs.filter(looksLikeDate);
            if (dateInputs.length >= values.length) inputs = dateInputs;
          }
          const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
          let count = 0;
          for (let i = 0; i < values.length; i += 1) {
            const input = inputs[i];
            if (!input) break;
            setter.call(input, values[i]);
            input.dispatchEvent(new Event('input', { bubbles: true }));
            input.dispatchEvent(new Event('change', { bubbles: true }));
            input.dispatchEvent(new Event('blur', { bubbles: true }));
            count += 1;
          }
          return count;
        }""",
        {"values": values, "preferDateInputs": prefer_date_inputs},
    )
    if changed < len(values):
        raise RuntimeError(f"Only filled {changed} visible inputs, expected {len(values)}")


def press_escape(page: Page) -> None:
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)


def wait_for_any_text(page: Page, texts: Iterable[str], timeout_seconds: int = 60) -> str:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        body = page.locator("body").inner_text(timeout=30_000)
        for text in texts:
            if text in body:
                return text
        time.sleep(1)
    raise TimeoutError(f"None of the expected texts appeared: {list(texts)}")


def row_texts(page: Page) -> list[str]:
    return page.evaluate(
        """() => Array.from(document.querySelectorAll('tr, .ant-table-row, .arco-table-tr, [role="row"]'))
          .map((row) => row.innerText || '')
          .map((text) => text.replace(/\\s+/g, ' ').trim())
          .filter(Boolean)"""
    )


def click_download_in_matching_row(page: Page, keywords: Iterable[str]) -> bool:
    required = [keyword for keyword in keywords if keyword]
    return bool(
        page.evaluate(
            """(required) => {
              const rows = Array.from(document.querySelectorAll('tr, .ant-table-row, .arco-table-tr, [role="row"]'));
              for (const row of rows) {
                const text = (row.innerText || '').replace(/\\s+/g, ' ').trim();
                if (!text || !required.every((keyword) => text.includes(keyword))) continue;
                const candidates = Array.from(row.querySelectorAll('a, button, span, div'))
                  .filter((el) => /下载/.test((el.innerText || '').trim()));
                const target = candidates[candidates.length - 1];
                if (target) {
                  target.click();
                  return true;
                }
              }
              return false;
            }""",
            required,
        )
    )


def click_first_download_action(page: Page) -> None:
    candidates = page.get_by_text("下载", exact=True)
    candidates.first.wait_for(state="visible", timeout=30_000)
    for item in candidates.all():
        if item.is_visible():
            item.click()
            return
    raise RuntimeError("No visible download action found")


def wait_and_click_download_action(
    page: Page,
    download_dir: Path,
    before: dict[str, tuple[int, float]],
    *,
    keywords: Iterable[str],
    timeout_seconds: int,
    refresh_text: str | None = None,
) -> Path:
    deadline = time.monotonic() + timeout_seconds
    last_rows: list[str] = []
    while time.monotonic() < deadline:
        last_rows = row_texts(page)
        if click_download_in_matching_row(page, keywords):
            return wait_for_new_download(download_dir, before, timeout_seconds=timeout_seconds)
        if refresh_text:
            try:
                click_button(page, refresh_text, timeout=3_000)
            except Exception:
                page.reload(wait_until="domcontentloaded", timeout=60_000)
        else:
            page.reload(wait_until="domcontentloaded", timeout=60_000)
        time.sleep(8)
    raise TimeoutError(f"Download action did not appear. Recent rows: {last_rows[:5]}")


def format_date(value: date) -> str:
    return value.strftime("%Y-%m-%d")
