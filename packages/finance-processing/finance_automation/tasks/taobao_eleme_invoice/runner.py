from __future__ import annotations

import json
import os
import time
from base64 import b64decode
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from playwright.sync_api import Page, sync_playwright

from ...chrome import ensure_cdp_browser
from ...paths import default_output_dir
from ...ui import browser_context, goto_with_retries


FAPIAO_SERVICE_URL = "https://nr.ele.me/app/eleme-nr-bfe-newretail/common-next#/pc/FapiaoService/"
INVOICE_TITLE_API_MARKER = "InvoiceTitleApi.pageQueryTitleList"
XBOT_ELEMENT_TIMEOUT_MS = 20_000
XBOT_SETTLE_TIMEOUT_MS = 2_000
EMAIL_DEFAULT_ENV = "TAOBAO_ELEME_INVOICE_EMAIL_DEFAULT"
EMAIL_BAOJI_ENV = "TAOBAO_ELEME_INVOICE_EMAIL_BAOJI"
TOTAL_USERNAME_ENV = "TAOBAO_ELEME_INVOICE_TOTAL_USERNAME"
TOTAL_PASSWORD_ENV = "TAOBAO_ELEME_INVOICE_TOTAL_PASSWORD"
RESTORE_USERNAME_ENV = "TAOBAO_ELEME_INVOICE_RESTORE_USERNAME"
RESTORE_PASSWORD_ENV = "TAOBAO_ELEME_INVOICE_RESTORE_PASSWORD"
TOTAL_ACCOUNT_HINT_ENV = "TAOBAO_ELEME_INVOICE_TOTAL_ACCOUNT_HINT"
LOGIN_MODE_ENV = "TAOBAO_ELEME_INVOICE_LOGIN_MODE"
LOGIN_MODE_MANUAL = "manual"
LOGIN_MODE_AUTO = "auto"

BAOJI_INVOICE_TITLES = (
    "宝鸡正能惠众商业运营管理有限公司陈仓园分公司",
    "宝鸡正能惠众商业运营管理有限公司吾悦分公司",
)


@dataclass(frozen=True)
class InvoiceProject:
    name: str
    entry_text: str
    requires_invoice_rule_agreement: bool = False
    repeat_entry_for_each_title: bool = False


@dataclass(frozen=True)
class InvoiceEmailConfig:
    default_email: str
    baoji_email: str

    @classmethod
    def from_env(cls) -> "InvoiceEmailConfig":
        default_email = os.environ.get(EMAIL_DEFAULT_ENV)
        baoji_email = os.environ.get(EMAIL_BAOJI_ENV)
        missing = [
            name
            for name, value in (
                (EMAIL_DEFAULT_ENV, default_email),
                (EMAIL_BAOJI_ENV, baoji_email),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"Missing invoice email environment variable(s): {', '.join(missing)}")
        return cls(default_email=default_email or "", baoji_email=baoji_email or "")


@dataclass(frozen=True)
class InvoiceAccountConfig:
    username: str
    password: str


@dataclass(frozen=True)
class InvoiceRunConfig:
    output_dir: Path = field(default_factory=default_output_dir)
    run_date: date | None = None
    target_year: int | None = None
    target_month: int | None = None
    cdp_endpoint: str = "http://127.0.0.1:9224"
    email: InvoiceEmailConfig | None = None
    total_account: InvoiceAccountConfig | None = None
    restore_account: InvoiceAccountConfig | None = None
    auto_launch_browser: bool = False
    close_browser: bool = False
    login_mode: str = LOGIN_MODE_MANUAL

    @classmethod
    def from_env(
        cls,
        *,
        output_dir: Path | None = None,
        run_date: date | None = None,
        target_year: int | None = None,
        target_month: int | None = None,
        cdp_endpoint: str = "http://127.0.0.1:9224",
        auto_launch_browser: bool = False,
        close_browser: bool = False,
        login_mode: str | None = None,
    ) -> "InvoiceRunConfig":
        resolved_login_mode = _validated_login_mode(login_mode or os.environ.get(LOGIN_MODE_ENV) or LOGIN_MODE_MANUAL)
        return cls(
            output_dir=output_dir or default_output_dir(),
            run_date=run_date,
            target_year=target_year,
            target_month=target_month,
            cdp_endpoint=cdp_endpoint,
            email=InvoiceEmailConfig.from_env(),
            total_account=(
                _account_from_env(TOTAL_USERNAME_ENV, TOTAL_PASSWORD_ENV, "total account")
                if resolved_login_mode == LOGIN_MODE_AUTO
                else None
            ),
            restore_account=(
                _account_from_env(RESTORE_USERNAME_ENV, RESTORE_PASSWORD_ENV, "restore account")
                if resolved_login_mode == LOGIN_MODE_AUTO
                else None
            ),
            auto_launch_browser=auto_launch_browser,
            close_browser=close_browser,
            login_mode=resolved_login_mode,
        )


@dataclass
class InvoiceTitleRun:
    title: str
    status: str
    email_route: str | None = None
    error: str | None = None


@dataclass
class InvoiceProjectRun:
    project: str
    status: str
    target_year: int
    target_month: int
    titles_total: int = 0
    submitted: int = 0
    skipped: int = 0
    error: str | None = None
    titles: list[InvoiceTitleRun] = field(default_factory=list)


@dataclass
class InvoiceRunManifest:
    status: str
    target_year: int
    target_month: int
    output_dir: str
    generated_at: str = field(
        default_factory=lambda: datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")
    )
    account_restore_status: str = "not_attempted"
    account_restore_error: str | None = None
    projects: list[InvoiceProjectRun] = field(default_factory=list)

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")


class InvoiceAutomation(Protocol):
    def prepare_invoice_service(self) -> None:
        ...

    def switch_to_total_account(self, account: InvoiceAccountConfig) -> None:
        ...

    def process_project(
        self,
        project: InvoiceProject,
        target_year: int,
        target_month: int,
        email_config: InvoiceEmailConfig,
    ) -> list[InvoiceTitleRun]:
        ...

    def restore_personal_account(self, account: InvoiceAccountConfig) -> None:
        ...


def previous_invoice_month(anchor: date | None = None) -> tuple[int, int]:
    current = anchor or datetime.now(ZoneInfo("Asia/Shanghai")).date()
    first_day = current.replace(day=1)
    last_day_previous_month = first_day - timedelta(days=1)
    return last_day_previous_month.year, last_day_previous_month.month


def invoice_projects() -> tuple[InvoiceProject, ...]:
    return (
        InvoiceProject("技术服务费", "去开票", requires_invoice_rule_agreement=False),
        InvoiceProject(
            "店铺推广费",
            "店铺推广费",
            requires_invoice_rule_agreement=True,
            repeat_entry_for_each_title=True,
        ),
        InvoiceProject(
            "呼单增值服务",
            "呼单/增值服务",
            requires_invoice_rule_agreement=False,
            repeat_entry_for_each_title=True,
        ),
    )


def parse_invoice_title_names(payload: dict[str, Any]) -> list[str]:
    data = payload.get("data", {})
    record_list = []
    if isinstance(data, dict):
        if isinstance(data.get("recordList"), list):
            record_list = data["recordList"]
        elif isinstance(data.get("data"), list):
            record_list = data["data"]
    return [item["titleName"] for item in record_list if isinstance(item, dict) and item.get("titleName")]


def invoice_title_names_from_payloads(payloads: list[dict[str, Any]]) -> tuple[list[str], bool]:
    names: list[str] = []
    seen_names: set[str] = set()
    saw_record_list = False
    for payload in payloads:
        if not _has_invoice_title_record_list(payload):
            continue
        saw_record_list = True
        for name in parse_invoice_title_names(payload):
            if name in seen_names:
                continue
            seen_names.add(name)
            names.append(name)
    return names, saw_record_list


def _has_invoice_title_record_list(payload: dict[str, Any]) -> bool:
    data = payload.get("data")
    return isinstance(data, dict) and (
        isinstance(data.get("recordList"), list) or isinstance(data.get("data"), list)
    )


def choose_invoice_email(title: str, config: InvoiceEmailConfig) -> str:
    return config.baoji_email if title in BAOJI_INVOICE_TITLES else config.default_email


def _validated_login_mode(value: str) -> str:
    normalized = value.strip().lower()
    if normalized not in {LOGIN_MODE_MANUAL, LOGIN_MODE_AUTO}:
        raise RuntimeError(
            f"Invalid {LOGIN_MODE_ENV}: {value!r}. Expected {LOGIN_MODE_MANUAL!r} or {LOGIN_MODE_AUTO!r}."
        )
    return normalized


def run_invoice(
    config: InvoiceRunConfig,
    *,
    automation: InvoiceAutomation | None = None,
) -> InvoiceRunManifest:
    if automation is not None:
        return _run_invoice_with_automation(config, automation)

    if config.auto_launch_browser:
        ensure_cdp_browser(config.cdp_endpoint)

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(config.cdp_endpoint)
        context = browser_context(browser)
        created_page = not context.pages
        page = context.new_page() if created_page else context.pages[-1]
        live_automation = PlaywrightInvoiceAutomation(page)
        try:
            manifest = _run_invoice_with_automation(config, live_automation)
        finally:
            if created_page and not page.is_closed():
                page.close()
            if config.close_browser:
                browser.close()
        return manifest


def _run_invoice_with_automation(
    config: InvoiceRunConfig,
    automation: InvoiceAutomation,
) -> InvoiceRunManifest:
    if config.email is None:
        raise RuntimeError("Invoice email config is required.")
    login_mode = _validated_login_mode(config.login_mode)
    if login_mode == LOGIN_MODE_AUTO:
        if config.total_account is None:
            raise RuntimeError("Invoice total account config is required for auto login mode.")
        if config.restore_account is None:
            raise RuntimeError("Invoice restore account config is required for auto login mode.")

    if config.target_year is not None or config.target_month is not None:
        if config.target_year is None or config.target_month is None:
            raise RuntimeError("target_year and target_month must be provided together.")
        target_year, target_month = config.target_year, config.target_month
    else:
        target_year, target_month = previous_invoice_month(config.run_date)
    if not 1 <= target_month <= 12:
        raise RuntimeError(f"Invalid target month: {target_month}")
    manifest_dir = config.output_dir / "invoice" / f"{target_year}-{target_month:02d}"
    manifest = InvoiceRunManifest(
        status="running",
        target_year=target_year,
        target_month=target_month,
        output_dir=str(manifest_dir),
    )
    manifest_path = manifest_dir / "manifest.json"
    manifest.write(manifest_path)
    total_account_ready = False

    try:
        if login_mode == LOGIN_MODE_AUTO:
            automation.switch_to_total_account(config.total_account)
            total_account_ready = True
        else:
            prepare = getattr(automation, "prepare_invoice_service", None)
            if callable(prepare):
                prepare()
        for project in invoice_projects():
            try:
                title_runs = automation.process_project(project, target_year, target_month, config.email)
                manifest.projects.append(
                    InvoiceProjectRun(
                        project=project.name,
                        status=_project_status(title_runs),
                        target_year=target_year,
                        target_month=target_month,
                        titles_total=len(title_runs),
                        submitted=sum(1 for item in title_runs if item.status == "submitted"),
                        skipped=sum(1 for item in title_runs if item.status == "skipped"),
                        titles=title_runs,
                    )
                )
                manifest.write(manifest_path)
            except Exception as exc:
                manifest.projects.append(
                    InvoiceProjectRun(
                        project=project.name,
                        status="failed",
                        target_year=target_year,
                        target_month=target_month,
                        error=str(exc),
                    )
                )
                manifest.status = "failed"
                manifest.write(manifest_path)
    except Exception as exc:
        manifest.projects.append(
            InvoiceProjectRun(
                project="account-switch",
                status="failed",
                target_year=target_year,
                target_month=target_month,
                error=str(exc),
            )
        )
        manifest.status = "failed"
        manifest.write(manifest_path)
    finally:
        if login_mode == LOGIN_MODE_AUTO and total_account_ready:
            try:
                automation.restore_personal_account(config.restore_account)
                manifest.account_restore_status = "success"
            except Exception as exc:
                manifest.account_restore_status = "failed"
                manifest.account_restore_error = str(exc)
                manifest.status = "failed"
        elif login_mode == LOGIN_MODE_AUTO:
            manifest.account_restore_status = "skipped_account_switch_failed"
        else:
            manifest.account_restore_status = "skipped_manual_login_mode"
        if manifest.status == "running":
            manifest.status = "success" if all(item.status in {"success", "partial"} for item in manifest.projects) else "failed"
        manifest.write(manifest_path)
    return manifest


class PlaywrightInvoiceAutomation:
    def __init__(self, page: Page) -> None:
        self.page = page
        self._submitted_scopes: set[tuple[str, str, int, int]] = set()

    def prepare_invoice_service(self) -> None:
        return

    def switch_to_total_account(self, account: InvoiceAccountConfig) -> None:
        _login_to_invoice_service(self.page, account)

    def restore_personal_account(self, account: InvoiceAccountConfig) -> None:
        _logout_current_account(self.page)
        _login_on_current_page(self.page, account)

    def process_project(
        self,
        project: InvoiceProject,
        target_year: int,
        target_month: int,
        email_config: InvoiceEmailConfig,
    ) -> list[InvoiceTitleRun]:
        print(f"[invoice] project={project.name} collect_titles start", flush=True)
        title_names = _open_project_and_collect_invoice_titles(self.page, project)
        print(f"[invoice] project={project.name} titles={len(title_names)}", flush=True)
        frame = _invoice_frame(self.page)
        results: list[InvoiceTitleRun] = []
        _ensure_invoice_remark_enabled(self.page, frame)
        for index, title in enumerate(title_names, start=1):
            frame = _invoice_frame(self.page)
            scope = (project.name, title, target_year, target_month)
            if scope in self._submitted_scopes:
                print(f"[invoice] project={project.name} title_index={index}/{len(title_names)} skipped=duplicate", flush=True)
                results.append(InvoiceTitleRun(title=title, status="skipped", error="duplicate_scope"))
                continue
            try:
                print(f"[invoice] project={project.name} title_index={index}/{len(title_names)} start", flush=True)
                result = _submit_title_invoice(self.page, frame, project, title, target_year, target_month, email_config)
                results.append(result)
                print(
                    f"[invoice] project={project.name} title_index={index}/{len(title_names)} status={result.status}",
                    flush=True,
                )
                if result.status == "submitted":
                    self._submitted_scopes.add(scope)
            except Exception as exc:
                print(
                    f"[invoice] project={project.name} title_index={index}/{len(title_names)} "
                    f"failed={type(exc).__name__}: {exc}",
                    flush=True,
                )
                results.append(InvoiceTitleRun(title=title, status="failed", error=str(exc)))
                if _is_structural_page_error(exc):
                    raise RuntimeError(f"{project.name} page structure failed on title {title}: {exc}") from exc
        return results


def _account_from_env(username_env: str, password_env: str, label: str) -> InvoiceAccountConfig:
    username = os.environ.get(username_env)
    password = os.environ.get(password_env)
    missing = [name for name, value in ((username_env, username), (password_env, password)) if not value]
    if missing:
        raise RuntimeError(f"Missing {label} environment variable(s): {', '.join(missing)}")
    return InvoiceAccountConfig(username=username or "", password=password or "")


def _project_status(title_runs: list[InvoiceTitleRun]) -> str:
    if not title_runs:
        return "success"
    if any(item.status == "failed" for item in title_runs):
        return "partial" if any(item.status in {"submitted", "skipped"} for item in title_runs) else "failed"
    return "success"


def _is_structural_page_error(exc: Exception) -> bool:
    message = str(exc)
    structural_markers = (
        "Visible input not found",
        "Visible text not found",
        "Invoice frame not ready",
        "Target page, context or browser has been closed",
        "Could not select invoice month",
        "Month picker years were not ready",
    )
    return any(marker in message for marker in structural_markers)


def _login_to_invoice_service(page: Page, account: InvoiceAccountConfig) -> None:
    print("[invoice] step=switch_to_total_account start", flush=True)
    goto_with_retries(page, FAPIAO_SERVICE_URL, "淘宝饿了么开票", wait_until="domcontentloaded")
    page.wait_for_timeout(2_000)
    if _login_form_ready(page, timeout_seconds=3):
        _login_on_current_page(page, account)
    elif _current_total_account_ready(page, account, timeout_seconds=10):
        print("[invoice] step=switch_to_total_account already_ready", flush=True)
    else:
        logout_clicked = _logout_current_account(page, ignore_missing=True)
        if not logout_clicked and _invoice_service_ready(page, timeout_seconds=5):
            raise RuntimeError("Could not confirm logout before switching to the total account.")
        if not _login_form_ready(page, timeout_seconds=20):
            raise RuntimeError("Login form did not appear after switching away from the current account.")
        _login_on_current_page(page, account)
    _open_finance_invoice_service(page)
    print("[invoice] step=switch_to_total_account ready", flush=True)


def _logout_current_account(page: Page, *, ignore_missing: bool = False) -> bool:
    try:
        _click_account_menu(page, timeout=XBOT_ELEMENT_TIMEOUT_MS)
    except Exception:
        if ignore_missing:
            return False
        raise
    clicked_logout = False
    try:
        _click_logout_action(page, timeout=XBOT_ELEMENT_TIMEOUT_MS)
        clicked_logout = True
    except Exception:
        if not ignore_missing:
            raise RuntimeError("Logout menu opened, but 退出登录 was not found.")
    try:
        _click_confirm_button(page, timeout=XBOT_ELEMENT_TIMEOUT_MS)
    except Exception:
        pass
    if clicked_logout and not ignore_missing and not _login_form_ready(page, timeout_seconds=20):
        raise RuntimeError("Logout was clicked, but the login form did not appear.")
    return clicked_logout


def _login_on_current_page(page: Page, account: InvoiceAccountConfig) -> None:
    if not _login_form_ready(page, timeout_seconds=10):
        goto_with_retries(page, FAPIAO_SERVICE_URL, "淘宝饿了么开票登录", wait_until="domcontentloaded")
        if not _login_form_ready(page, timeout_seconds=10):
            raise RuntimeError("Login form is not ready; stop before retrying account login.")
    try:
        _click_visible_text(page, ("账号密码",), timeout=3_000)
    except Exception:
        pass
    _fill_login_username(page, account.username)
    _fill_login_password(page, account.password)
    _click_login_policy_if_needed(page)
    _click_login_submit_once(page)
    _wait_after_login_submit(page, timeout_seconds=30)
    if not _invoice_service_ready(page, timeout_seconds=15):
        _open_finance_invoice_service(page)
    if not _invoice_service_ready(page, timeout_seconds=5):
        raise RuntimeError("Invoice service did not become ready after one login attempt.")


def _invoice_service_ready(page: Page, timeout_seconds: int = 10) -> bool:
    try:
        _invoice_frame(page, timeout_seconds=timeout_seconds)
        return True
    except Exception:
        return False


def _current_total_account_ready(page: Page, account: InvoiceAccountConfig, timeout_seconds: int) -> bool:
    if not _invoice_service_ready(page, timeout_seconds=timeout_seconds):
        return False
    hints = [value for value in (os.environ.get(TOTAL_ACCOUNT_HINT_ENV), account.username) if value]
    if not hints:
        return False
    try:
        body = page.locator("body").inner_text(timeout=3_000)
    except Exception:
        return False
    return any(hint in body for hint in hints)


def _login_form_ready(page: Page, timeout_seconds: int = 10) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            inputs = page.locator('input[placeholder*="账号"], input[placeholder*="密码"], input[type="password"]')
            if inputs.count() >= 2:
                return True
        except Exception:
            pass
        try:
            body = page.locator("body").inner_text(timeout=2_000)
            if "账号密码" in body or ("登录" in body and "密码" in body):
                return True
        except Exception:
            pass
        page.wait_for_timeout(500)
    return False


def _fill_login_username(page: Page, username: str) -> None:
    for selector in (
        'input[placeholder="请输入您的账号"]',
        'input[placeholder*="账号"]',
        'input[placeholder*="手机号"]',
        'input[placeholder*="用户名"]',
    ):
        if _fill_first_matching_login_input(page, selector, username):
            return
    raise RuntimeError("Login username input not found.")


def _fill_login_password(page: Page, password: str) -> None:
    for selector in (
        'input[placeholder="请输入您的密码"]',
        'input[type="password"]',
        'input[placeholder*="密码"]',
    ):
        if _fill_first_matching_login_input(page, selector, password):
            return
    raise RuntimeError("Login password input not found.")


def _fill_first_matching_login_input(page: Page, selector: str, value: str) -> bool:
    try:
        locator = page.locator(selector)
        locator.first.wait_for(state="visible", timeout=5_000)
        for item in locator.all():
            if item.is_visible() and item.is_enabled():
                item.click(timeout=5_000)
                item.press("Control+A", timeout=5_000)
                item.press("Backspace", timeout=5_000)
                item.type(value, delay=45, timeout=30_000)
                return True
    except Exception:
        return False
    return False


def _click_login_submit_once(page: Page) -> None:
    buttons = page.locator("button, [role='button']")
    buttons.first.wait_for(state="visible", timeout=10_000)
    for item in buttons.all():
        if not item.is_visible() or not item.is_enabled():
            continue
        text = (item.inner_text(timeout=1_000) or "").replace(" ", "").strip()
        if text == "登录":
            item.click(timeout=10_000)
            return
    _click_visible_text(page, ("登 录", "登录"), timeout=10_000)


def _wait_after_login_submit(page: Page, timeout_seconds: int) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if _invoice_service_ready(page, timeout_seconds=1):
            return
        if not _login_form_ready(page, timeout_seconds=1):
            return
        try:
            body = page.locator("body").inner_text(timeout=1_000)
        except Exception:
            body = ""
        if any(marker in body for marker in ("验证码", "滑动", "账号异常", "风险", "安全验证")):
            _raise_login_page_error(page)
        page.wait_for_timeout(500)
    if _login_form_ready(page, timeout_seconds=1):
        _raise_login_page_error(page)


def _raise_login_page_error(page: Page) -> None:
    try:
        body = page.locator("body").inner_text(timeout=3_000)
    except Exception:
        body = ""
    if any(marker in body for marker in ("验证码", "滑动", "账号异常", "风险", "安全验证")):
        raise RuntimeError("Login requires manual verification or account risk handling; stopped after one attempt.")
    raise RuntimeError("Login page is still visible after one submit attempt; stopped to avoid repeated login retries.")


def _click_login_policy_if_needed(page: Page) -> None:
    candidates = page.locator(".eb-login-policy-trigger, .eb-login-policy-checkbox, label, input[type='checkbox']")
    for item in candidates.all():
        try:
            if not item.is_visible() or not item.is_enabled():
                continue
            checked = item.evaluate(
                """(node) => {
                  const checkbox = node.matches('input[type="checkbox"]') ? node : node.querySelector?.('input[type="checkbox"]');
                  return checkbox ? Boolean(checkbox.checked) : false;
                }"""
            )
            if checked:
                return
            text = item.evaluate("(node) => node.innerText || node.parentElement?.innerText || ''")
            if "已阅读" in text or "同意" in text or item.evaluate("(node) => node.matches('input[type=\"checkbox\"]')"):
                item.click(timeout=5_000)
                return
        except Exception:
            continue


def _click_logout_action(page: Page, *, timeout: int) -> None:
    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        clicked = page.evaluate(
            r"""() => {
              const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const candidates = Array.from(document.querySelectorAll(
                '.eb-setting-footer .eb-setting-item, .eb-setting-item, .eb-popover-inner-content div, [role="menuitem"], button, a'
              )).filter(isVisible);
              const target = candidates.find((node) => normalize(node.innerText || node.textContent) === '退出登录')
                || candidates.find((node) => normalize(node.innerText || node.textContent).includes('退出登录'));
              if (!target) return false;
              target.scrollIntoView({ block: 'center', inline: 'center' });
              target.click();
              return true;
            }"""
        )
        if clicked:
            return
        page.wait_for_timeout(300)
    _click_visible_text(page, ("退出登录",), timeout=1_000)


def _click_confirm_button(page: Page, *, timeout: int) -> None:
    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        clicked = page.evaluate(
            r"""() => {
              const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
              const isVisible = (el) => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const buttons = Array.from(document.querySelectorAll(
                '.eb-common-modal-confirm-btns button, .tbVariableLess-modal-confirm-btns button, button'
              )).filter(isVisible);
              const target = buttons.find((node) => ['确 定', '确定'].includes(normalize(node.innerText || node.textContent)));
              if (!target) return false;
              target.click();
              return true;
            }"""
        )
        if clicked:
            return
        page.wait_for_timeout(300)
    _click_visible_text(page, ("确 定", "确定"), timeout=1_000)


def _open_finance_invoice_service(page: Page) -> None:
    if _invoice_service_ready(page, timeout_seconds=3):
        return
    try:
        _click_visible_text(page, ("财务",), timeout=30_000)
        _click_visible_text(page, ("开票服务",), timeout=30_000)
        _invoice_frame(page)
        return
    except Exception:
        pass
    goto_with_retries(page, FAPIAO_SERVICE_URL, "淘宝饿了么开票", wait_until="domcontentloaded")
    _invoice_frame(page)


def _invoice_frame(page: Page, timeout_seconds: int = 60) -> Any:
    deadline = time.monotonic() + timeout_seconds
    last_urls: list[str] = []
    while time.monotonic() < deadline:
        for frame in page.frames:
            last_urls.append(frame.url)
            if "fin-invoice-combo-web" in frame.url:
                return frame
        for frame in page.frames:
            if frame == page.main_frame:
                continue
            if _frame_has_any_text(frame, ("去开票", "技术服务费", "店铺推广费")):
                return frame
        page.wait_for_timeout(500)
    raise RuntimeError(f"Invoice frame not ready. Frames: {last_urls[-8:]}")


def _wait_invoice_create_frame(page: Page, timeout_seconds: int = 30) -> Any:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        for frame in page.frames:
            if "fin-invoice-combo-web" not in frame.url:
                continue
            if "/invoice-issue-old/create" in frame.url and _frame_has_any_text(
                frame, ("发票抬头", "请输入搜索发票抬头", "技术服务费")
            ):
                return frame
        page.wait_for_timeout(500)
    return _invoice_frame(page, timeout_seconds=5)


def _wait_invoice_create_frame_strict(page: Page, timeout_seconds: int = 30) -> Any:
    deadline = time.monotonic() + timeout_seconds
    last_urls: list[str] = []
    while time.monotonic() < deadline:
        for frame in page.frames:
            last_urls.append(frame.url)
            if "fin-invoice-combo-web" not in frame.url or "/invoice-issue-old/create" not in frame.url:
                continue
            if _frame_has_any_text(frame, ("发票抬头", "店铺推广费", "呼单/增值服务", "数字化电子普通发票")):
                return frame
        page.wait_for_timeout(500)
    raise RuntimeError(f"Invoice create frame not ready after clicking 去开票. Frames: {last_urls[-8:]}")


def _wait_invoice_month_frame(page: Page, timeout_seconds: int = 30) -> Any:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        for frame in page.frames:
            if "fin-invoice-combo-web" not in frame.url:
                continue
            if _frame_has_any_text(frame, ("开票月份", "开始月份")):
                return frame
            try:
                target = frame.locator('input[placeholder="开始月份"]').first
                target.wait_for(state="visible", timeout=500)
                return frame
            except Exception:
                pass
        page.wait_for_timeout(500)
    raise RuntimeError("Invoice month step did not appear after clicking 下一步.")


def _open_project_and_collect_invoice_titles(page: Page, project: InvoiceProject) -> list[str]:
    seen_payloads: list[dict[str, Any]] = []
    hit_count = 0
    response_summaries: list[str] = []
    cdp_hits: list[dict[str, Any]] = []
    cdp_processed: set[str] = set()
    cdp_session = page.context.new_cdp_session(page)
    cdp_session.send("Network.enable")

    def handle_response(response: Any) -> None:
        nonlocal hit_count
        if INVOICE_TITLE_API_MARKER not in response.url:
            return
        hit_count += 1
        status = getattr(response, "status", None)
        response_summaries.append(f"hit={hit_count},status={status}")
        try:
            payload = response.json()
            seen_payloads.append(payload)
            response_summaries.append(_invoice_title_payload_summary(payload))
        except Exception:
            try:
                payload = json.loads(response.text())
                seen_payloads.append(payload)
                response_summaries.append(_invoice_title_payload_summary(payload))
            except Exception as exc:
                response_summaries.append(f"parse_error={type(exc).__name__}")

    def handle_cdp_response(params: dict[str, Any]) -> None:
        response = params.get("response") or {}
        url = response.get("url") or ""
        if INVOICE_TITLE_API_MARKER not in url:
            return
        cdp_hits.append({"requestId": params.get("requestId"), "status": response.get("status")})

    page.on("response", handle_response)
    page.context.on("response", handle_response)
    cdp_session.on("Network.responseReceived", handle_cdp_response)
    try:
        _open_invoice_service_after_listener(page)
        frame = _invoice_frame(page)
        if project.name != "技术服务费" and "/invoice-issue-old/create" not in frame.url:
            _click_new_invoice_entry(frame)
            frame = _wait_invoice_create_frame_strict(page)
        _click_project_entry(frame, project)
        if project.name == "技术服务费":
            frame = _wait_invoice_create_frame(page)
        else:
            page.wait_for_timeout(1_000)
        _click_common_electronic_invoice_type(frame)
        _focus_invoice_title_input(frame)
        deadline = time.monotonic() + 20
        saw_record_list = False
        while time.monotonic() < deadline:
            _drain_cdp_invoice_title_payloads(cdp_session, cdp_hits, cdp_processed, seen_payloads, response_summaries)
            names, saw_record_list = invoice_title_names_from_payloads(seen_payloads)
            if names:
                return names
            page.wait_for_timeout(500)
        if saw_record_list:
            return []
    finally:
        page.remove_listener("response", handle_response)
        page.context.remove_listener("response", handle_response)
        try:
            cdp_session.detach()
        except Exception:
            pass
    summary = "; ".join(response_summaries[-8:]) or "no matching response"
    raise RuntimeError(
        f"Invoice title list did not load for project {project.name}. "
        f"response_hits={hit_count}, cdp_hits={len(cdp_hits)}, "
        f"parsed_payloads={len(seen_payloads)}, summary={summary}"
    )


def _drain_cdp_invoice_title_payloads(
    cdp_session: Any,
    cdp_hits: list[dict[str, Any]],
    cdp_processed: set[str],
    seen_payloads: list[dict[str, Any]],
    response_summaries: list[str],
) -> None:
    for hit in cdp_hits:
        request_id = hit.get("requestId")
        if not request_id or request_id in cdp_processed:
            continue
        try:
            body_result = cdp_session.send("Network.getResponseBody", {"requestId": request_id})
        except Exception:
            continue
        cdp_processed.add(request_id)
        body = body_result.get("body") or ""
        if body_result.get("base64Encoded"):
            body = b64decode(body).decode("utf-8", errors="replace")
        try:
            payload = json.loads(body)
        except Exception as exc:
            response_summaries.append(f"cdp_status={hit.get('status')},parse_error={type(exc).__name__}")
            continue
        seen_payloads.append(payload)
        response_summaries.append(f"cdp_status={hit.get('status')}")
        response_summaries.append(_invoice_title_payload_summary(payload))


def _invoice_title_payload_summary(payload: dict[str, Any]) -> str:
    data = payload.get("data")
    if not isinstance(data, dict):
        return f"payload_keys={sorted(payload.keys())[:8]},data_type={type(data).__name__}"
    record_list = data.get("recordList")
    nested_data = data.get("data")
    return (
        f"payload_keys={sorted(payload.keys())[:8]},"
        f"data_keys={sorted(data.keys())[:8]},"
        f"recordList_type={type(record_list).__name__},"
        f"data_list_type={type(nested_data).__name__}"
    )


def _open_invoice_service_after_listener(page: Page) -> None:
    if page.url == FAPIAO_SERVICE_URL:
        frame = _invoice_frame(page)
        _return_to_invoice_index_if_needed(page, frame)
    else:
        goto_with_retries(page, FAPIAO_SERVICE_URL, "淘宝饿了么开票", wait_until="domcontentloaded")
        frame = _invoice_frame(page)
        _return_to_invoice_index_if_needed(page, frame)


def _return_to_invoice_index_if_needed(page: Page, frame: Any) -> None:
    if "/invoice-issue-old/create" not in frame.url:
        return
    try:
        _click_visible_text(frame, ("平台开票/", "平台开票"), timeout=XBOT_ELEMENT_TIMEOUT_MS)
    except Exception:
        goto_with_retries(page, FAPIAO_SERVICE_URL, "淘宝饿了么开票", wait_until="domcontentloaded")
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        index_frame = _invoice_frame(page, timeout_seconds=5)
        if "/invoice-issue-old/create" not in index_frame.url and _frame_has_any_text(index_frame, ("去开票", "抬头管理")):
            return
        page.wait_for_timeout(500)
    raise RuntimeError("Could not return to invoice index page from create page.")


def _submit_title_invoice(
    page: Page,
    frame: Any,
    project: InvoiceProject,
    title: str,
    target_year: int,
    target_month: int,
    email_config: InvoiceEmailConfig,
) -> InvoiceTitleRun:
    if project.repeat_entry_for_each_title:
        print(f"[invoice] step=project_entry title={title}", flush=True)
        _click_project_entry(frame, project)
        page.wait_for_timeout(500)
    print(f"[invoice] step=invoice_type title={title}", flush=True)
    _click_common_electronic_invoice_type(frame)
    _ensure_invoice_remark_enabled(page, frame)
    print(f"[invoice] step=fill_title title={title}", flush=True)
    _fill_invoice_title(frame, title)
    print(f"[invoice] step=select_title title={title}", flush=True)
    _select_invoice_title(frame, title)
    print(f"[invoice] step=next_to_amount title={title}", flush=True)
    page.wait_for_timeout(500)
    frame = _click_next_to_amount(page, frame, title)
    print(f"[invoice] step=wait_amount title={title}", flush=True)
    print(f"[invoice] step=select_month title={title}", flush=True)
    _select_invoice_month(page, frame, target_year, target_month)
    page.wait_for_timeout(XBOT_SETTLE_TIMEOUT_MS)
    if _frame_has_any_text(frame, ("暂无数据",)):
        _click_visible_text(frame, ("上一步",), timeout=XBOT_ELEMENT_TIMEOUT_MS)
        return InvoiceTitleRun(title=title, status="skipped", error="暂无数据")
    amount_summary = _billable_amount_summary(frame)
    print(
        f"[invoice] step=amount_check title={title} "
        f"remaining={amount_summary.get('remaining')} current={amount_summary.get('current')} "
        f"total={amount_summary.get('total')}",
        flush=True,
    )
    if not amount_summary.get("has_billable"):
        _click_visible_text(frame, ("上一步",), timeout=XBOT_ELEMENT_TIMEOUT_MS)
        return InvoiceTitleRun(title=title, status="skipped", error=amount_summary.get("reason") or "剩余可开票金额为0")
    print(f"[invoice] step=next_to_contact title={title}", flush=True)
    _click_next_button(frame)
    email = choose_invoice_email(title, email_config)
    route = "baoji" if title in BAOJI_INVOICE_TITLES else "default"
    print(f"[invoice] step=fill_email title={title} route={route}", flush=True)
    _fill_contact_email(frame, email)
    print(f"[invoice] step=next_to_confirm title={title}", flush=True)
    _click_next_button(frame)
    _confirm_contact_update_if_present(frame)
    if project.requires_invoice_rule_agreement:
        _click_visible_text(frame, ("同意开票规则",), timeout=XBOT_ELEMENT_TIMEOUT_MS)
    print(f"[invoice] step=submit title={title}", flush=True)
    _click_submit_button(frame)
    page.wait_for_timeout(1_000)
    print(f"[invoice] step=again title={title}", flush=True)
    _click_visible_text(frame, ("再开一张",), timeout=XBOT_ELEMENT_TIMEOUT_MS)
    return InvoiceTitleRun(title=title, status="submitted", email_route=route)


def _click_submit_button(frame: Any) -> None:
    try:
        buttons = frame.locator("button.tbVariableLess-btn-primary")
        for index in range(buttons.count() - 1, -1, -1):
            button = buttons.nth(index)
            if button.is_visible() and button.is_enabled():
                text = button.inner_text(timeout=3_000).replace(" ", "")
                if text == "提交":
                    button.scroll_into_view_if_needed(timeout=XBOT_ELEMENT_TIMEOUT_MS)
                    button.click(timeout=XBOT_ELEMENT_TIMEOUT_MS, force=True)
                    return
    except Exception:
        pass
    clicked = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, '');
          const buttons = Array.from(document.querySelectorAll('button')).filter((button) => isVisible(button) && !button.disabled);
          const target = buttons.find((button) => normalize(button.innerText || button.textContent) === '提交');
          if (!target) return false;
          target.scrollIntoView({ block: 'center', inline: 'center' });
          for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
            target.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, view: window }));
          }
          return true;
        }"""
    )
    if not clicked:
        raise RuntimeError("Submit button not found.")


def _click_next_to_amount(page: Page, frame: Any, title: str) -> Any:
    _click_next_button(frame)
    try:
        return _wait_invoice_month_frame(page)
    except Exception as first_error:
        print(f"[invoice] step=next_to_amount_retry title={title} reason={first_error}", flush=True)
        retry_frame = _wait_invoice_create_frame(page, timeout_seconds=5)
        _click_next_button(retry_frame)
        return _wait_invoice_month_frame(page, timeout_seconds=20)


def _click_project_entry(frame: Any, project: InvoiceProject) -> None:
    if project.name == "技术服务费":
        try:
            target = frame.locator(
                '#invoice-issue-card a[href*="/fin-invoice-combo-web/invoice-issue-old/create"]'
            ).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS)
            return
        except Exception:
            pass
    if _click_project_entry_by_xbot_selector(frame, project):
        return
    _click_visible_text(frame, (project.entry_text, project.name), timeout=XBOT_ELEMENT_TIMEOUT_MS)


def _click_new_invoice_entry(frame: Any) -> None:
    for selector in (
        '#invoice-issue-card a[href*="/fin-invoice-combo-web/invoice-issue-old/create"]',
        '#invoice-issue-card a[href*="/invoice-issue-old/create"]',
        'a[href*="/fin-invoice-combo-web/invoice-issue-old/create"]',
        'a[href*="/invoice-issue-old/create"]',
    ):
        try:
            target = frame.locator(selector).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS)
            return
        except Exception:
            continue
    raise RuntimeError("New invoice 去开票 link not found.")


def _click_common_electronic_invoice_type(frame: Any) -> None:
    try:
        option = frame.get_by_text("数字化电子普通发票", exact=True).first
        option.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
        option.scroll_into_view_if_needed(timeout=XBOT_ELEMENT_TIMEOUT_MS)
        option.click(timeout=XBOT_ELEMENT_TIMEOUT_MS, force=True)
        _assert_common_invoice_type_selected(frame)
        return
    except Exception:
        pass
    clicked = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
          const formItems = Array.from(document.querySelectorAll('.tbVariableLess-form-item, .ant-form-item')).filter(isVisible);
          const invoiceTypeItem = formItems.find((item) => /发票类型/.test(item.innerText || item.textContent || ''));
          const scope = invoiceTypeItem || document;
          const candidates = Array.from(scope.querySelectorAll(
            'div[class*="tab-select-container"], .style_tab-select-container__c3btm, div[class*="table-select"]'
          )).filter(isVisible);
          const target = candidates.find((node) => {
            const text = normalize(node.innerText || node.textContent);
            return text.includes('数字化电子普通发票') && !text.includes('专用发票');
          });
          if (!target) return false;
          target.scrollIntoView({ block: 'center', inline: 'center' });
          for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
            target.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, view: window }));
          }
          return true;
        }"""
    )
    if clicked:
        _assert_common_invoice_type_selected(frame)
        return
    raise RuntimeError("Could not select 数字化电子普通发票.")


def _assert_common_invoice_type_selected(frame: Any) -> None:
    selected = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
          const formItems = Array.from(document.querySelectorAll('.tbVariableLess-form-item, .ant-form-item')).filter(isVisible);
          const invoiceTypeItem = formItems.find((item) => /发票类型/.test(item.innerText || item.textContent || ''));
          const scope = invoiceTypeItem || document;
          const candidates = Array.from(scope.querySelectorAll(
            'div[class*="tab-select-container"], .style_tab-select-container__c3btm, div[class*="table-select"]'
          )).filter(isVisible).map((node) => ({
            text: normalize(node.innerText || node.textContent),
            cls: String(node.className || ''),
            border: window.getComputedStyle(node).borderColor,
            bg: window.getComputedStyle(node).backgroundColor,
          }));
          const ordinary = candidates.find((node) => node.text.includes('数字化电子普通发票') && !node.text.includes('专用发票'));
          const special = candidates.find((node) => node.text.includes('数字化电子专用发票') || node.text.includes('专用发票'));
          const looksSelected = (node) => {
            if (!node) return false;
            return /active|checked|selected|success/.test(node.cls)
              || /255,\s*80,\s*0|255,\s*96,\s*0|255,\s*106,\s*0/.test(node.border)
              || /255,\s*80,\s*0|255,\s*96,\s*0|255,\s*106,\s*0/.test(node.bg);
          };
          return {
            ordinarySelected: looksSelected(ordinary),
            specialSelected: looksSelected(special),
            ordinaryText: ordinary ? ordinary.text : '',
            specialText: special ? special.text : '',
            candidates,
          };
        }"""
    )
    if selected.get("specialSelected"):
        raise RuntimeError(f"专用发票 appears selected; ordinary invoice is required. State: {selected}")
    if not selected.get("ordinaryText"):
        raise RuntimeError(f"数字化电子普通发票 option not found. State: {selected}")


def _click_next_button(frame: Any) -> None:
    try:
        buttons = frame.locator("button").filter(has_text="下一步")
        for index in range(buttons.count() - 1, -1, -1):
            button = buttons.nth(index)
            if button.is_visible() and button.is_enabled():
                button.scroll_into_view_if_needed(timeout=XBOT_ELEMENT_TIMEOUT_MS)
                button.click(timeout=XBOT_ELEMENT_TIMEOUT_MS, force=True)
                return
    except Exception:
        pass
    clicked = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
          const buttons = Array.from(document.querySelectorAll(
            'button.tbVariableLess-btn-primary, button[class*="style_form-button"], button'
          )).filter((button) => isVisible(button) && !button.disabled && normalize(button.innerText || button.textContent) === '下一步');
          const target = buttons[buttons.length - 1];
          if (!target) return false;
          target.scrollIntoView({ block: 'center', inline: 'center' });
          for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {
            target.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, view: window }));
          }
          return true;
        }"""
    )
    if clicked:
        return
    _click_visible_text(frame, ("下一步",), timeout=XBOT_ELEMENT_TIMEOUT_MS)


def _click_project_entry_by_xbot_selector(frame: Any, project: InvoiceProject) -> bool:
    return bool(
        frame.evaluate(
            r"""(project) => {
              const isVisible = (el) => {
                if (!el) return false;
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
              let target = null;
              if (project.name === '技术服务费') {
                target = Array.from(document.querySelectorAll(
                  '#invoice-issue-card a[href*="/fin-invoice-combo-web/invoice-issue-old/create"], a[href*="/fin-invoice-combo-web/invoice-issue-old/create"]'
                )).find((node) => isVisible(node) && normalize(node.innerText || node.textContent).includes('去开票'));
              } else {
                target = Array.from(document.querySelectorAll(
                  '.style_tab-select-container__c3btm, div[class*="tab-select-container"]'
                )).find((node) => isVisible(node) && normalize(node.innerText || node.textContent) === project.entryText);
              }
              if (!target) return false;
              target.scrollIntoView({ block: 'center', inline: 'center' });
              target.click();
              return true;
            }""",
            {"name": project.name, "entryText": project.entry_text},
        )
    )


def _click_account_menu(page: Page, *, timeout: int) -> None:
    for selector in (
        ".eb-header-setting-wrap .eb-popover-trigger",
        ".eb-header-setting-wrap",
        'span[aria-label="setting"]',
        'svg[data-icon="setting"]',
        ".anticon-setting",
    ):
        try:
            target = page.locator(selector).first
            target.wait_for(state="visible", timeout=timeout)
            target.click(timeout=timeout)
            return
        except Exception:
            continue

    deadline = time.monotonic() + timeout / 1000
    while time.monotonic() < deadline:
        clicked = page.evaluate(
            r"""() => {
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
              const selectors = [
                '.eb-header-setting-wrap',
                '.eb-header-setting-wrap .eb-popover-trigger',
                'span[aria-label="setting"]',
                'svg[data-icon="setting"]',
                '.anticon-setting',
              ];
              for (const selector of selectors) {
                const target = Array.from(document.querySelectorAll(selector)).find(isVisible);
                if (target) {
                  const settingWrap = target.closest('.eb-header-setting-wrap') || target;
                  const trigger = settingWrap.querySelector?.('.eb-popover-trigger, span[aria-label="setting"], svg[data-icon="setting"], .anticon-setting');
                  fireClick(trigger || target.closest('.eb-popover-trigger') || target);
                  return true;
                }
              }
              return false;
            }"""
        )
        if clicked:
            return
        page.wait_for_timeout(300)
    _click_visible_text(page, ("账号",), timeout=1_000)


def _ensure_invoice_remark_enabled(page: Page, frame: Any) -> None:
    if _frame_has_any_text(frame, ("不需要",)):
        _click_visible_text(frame, ("发票备注", "不需要"), timeout=XBOT_ELEMENT_TIMEOUT_MS)
        page.wait_for_timeout(500)


def _focus_invoice_title_input(frame: Any) -> None:
    for selector in (
        'div[class*="invoice-title-select"] input[role="combobox"][type="search"]',
        '.style_invoice-title-select__2j1tf input[role="combobox"][type="search"]',
    ):
        try:
            target = frame.locator(selector).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS)
            return
        except Exception:
            continue

    for selector in ('input[placeholder*="发票抬头"]', 'input[placeholder*="搜索发票抬头"]'):
        try:
            target = frame.locator(selector).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS)
            return
        except Exception:
            continue

    focused = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const inputs = Array.from(document.querySelectorAll('input')).filter(isVisible);
          const input = inputs.find((node) => /发票抬头|搜索发票抬头/.test(node.placeholder || ''));
          if (!input) return false;
          input.scrollIntoView({ block: 'center', inline: 'center' });
          input.focus();
          input.click();
          return true;
        }"""
    )
    if focused:
        return
    _click_visible_text(frame, ("发票抬头", "请输入搜索发票抬头"), timeout=XBOT_ELEMENT_TIMEOUT_MS)


def _fill_invoice_title(frame: Any, title: str) -> None:
    if _type_invoice_title_like_xbot(frame, title):
        return
    for selector in (
        'div[class*="invoice-title-select"] input[role="combobox"][type="search"]',
        '.style_invoice-title-select__2j1tf input[role="combobox"][type="search"]',
    ):
        try:
            target = frame.locator(selector).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.fill(title, timeout=XBOT_ELEMENT_TIMEOUT_MS)
            return
        except Exception:
            continue
    if _fill_invoice_title_input_by_dom(frame, title):
        return
    _fill_first_visible_input(frame, title, preferred_placeholders=("发票抬头", "请输入搜索发票抬头"))


def _type_invoice_title_like_xbot(frame: Any, title: str) -> bool:
    try:
        selector = (
            'div[class*="invoice-title-select"] input[role="combobox"][type="search"], '
            '.style_invoice-title-select__2j1tf input[role="combobox"][type="search"]'
        )
        input_box = frame.locator(selector).first
        input_box.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
        input_box.scroll_into_view_if_needed(timeout=XBOT_ELEMENT_TIMEOUT_MS)
        input_box.click(timeout=XBOT_ELEMENT_TIMEOUT_MS, force=True)
        input_box.press("Control+A", timeout=3_000)
        input_box.press("Backspace", timeout=3_000)
        input_box.type(title, delay=15, timeout=XBOT_ELEMENT_TIMEOUT_MS)
        return True
    except Exception:
        return False


def _select_invoice_title(frame: Any, title: str) -> None:
    deadline = time.monotonic() + XBOT_ELEMENT_TIMEOUT_MS / 1000
    while time.monotonic() < deadline:
        clicked = frame.evaluate(
            r"""(title) => {
              const isVisible = (el) => {
                if (!el) return false;
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
              const option = Array.from(document.querySelectorAll(
                '.tbVariableLess-select-item-option, [role="option"]'
              )).find((node) => isVisible(node) && normalize(node.innerText || node.textContent).includes(title));
              if (!option) return false;
              const target = option.querySelector('div[class*="title-container"]') || option;
              target.scrollIntoView({ block: 'center', inline: 'center' });
              target.click();
              return true;
            }""",
            title,
        )
        if clicked:
            return
        time.sleep(0.3)
    _click_visible_text(frame, ("选择抬头", title), timeout=1_000)


def _fill_contact_email(frame: Any, email: str) -> None:
    for selector in (
        'input[placeholder="请输入联系邮箱"]',
        'input[placeholder*="联系邮箱"]',
        'input[placeholder*="邮箱"]',
    ):
        try:
            target = frame.locator(selector).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS, force=True)
            target.fill(email, timeout=XBOT_ELEMENT_TIMEOUT_MS)
            value = target.input_value(timeout=3_000)
            if value == email:
                return
        except Exception:
            continue
    if _fill_contact_email_by_dom(frame, email):
        return
    raise RuntimeError("Could not fill contact email.")


def _fill_contact_email_by_dom(frame: Any, email: str) -> bool:
    return bool(
        frame.evaluate(
            r"""(email) => {
              const isVisible = (el) => {
                if (!el) return false;
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const input = Array.from(document.querySelectorAll('input'))
                .find((node) => isVisible(node) && /联系邮箱|邮箱/.test(node.placeholder || ''));
              if (!input) return false;
              input.scrollIntoView({ block: 'center', inline: 'center' });
              input.focus();
              input.click();
              const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set;
              if (setter) {
                setter.call(input, email);
              } else {
                input.value = email;
              }
              input.dispatchEvent(new InputEvent('input', { bubbles: true, data: email, inputType: 'insertText' }));
              input.dispatchEvent(new Event('change', { bubbles: true }));
              return input.value === email;
            }""",
            email,
        )
    )


def _fill_invoice_title_input_by_dom(frame: Any, title: str) -> bool:
    return bool(
        frame.evaluate(
            r"""(title) => {
              const isVisible = (el) => {
                if (!el) return false;
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
              };
              const canUseInput = (el) => {
                if (!el || el.tagName !== 'INPUT' || !isVisible(el) || el.disabled || el.readOnly) return false;
                const type = (el.type || '').toLowerCase();
                return ['', 'text', 'search'].includes(type);
              };
              const allInputs = Array.from(document.querySelectorAll('input'));
              const placeholderInput = allInputs.find((node) => {
                const placeholder = node.placeholder || '';
                return canUseInput(node) && /发票抬头|搜索发票抬头/.test(placeholder);
              });

              let labelInput = null;
              const labelNode = Array.from(document.querySelectorAll('label, .tbVariableLess-form-item-label, .ant-form-item-label, div, span'))
                .find((node) => isVisible(node) && /发票抬头/.test(node.innerText || node.textContent || ''));
              if (labelNode) {
                let root = labelNode;
                for (let i = 0; i < 6 && root && !labelInput; i += 1) {
                  labelInput = Array.from(root.querySelectorAll('input')).find(canUseInput);
                  root = root.parentElement;
                }
              }

              const xbotInput = document.querySelector('div[class*="invoice-title-select"] input[role="combobox"][type="search"], .style_invoice-title-select__2j1tf input[role="combobox"][type="search"]');
              const input = canUseInput(xbotInput) ? xbotInput : (placeholderInput || labelInput);
              if (!input) return false;

              input.scrollIntoView({ block: 'center', inline: 'center' });
              input.focus();
              input.click();
              const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value')?.set;
              if (setter) {
                setter.call(input, title);
              } else {
                input.value = title;
              }
              input.dispatchEvent(new InputEvent('input', { bubbles: true, data: title, inputType: 'insertText' }));
              input.dispatchEvent(new Event('change', { bubbles: true }));
              input.dispatchEvent(new KeyboardEvent('keyup', { bubbles: true, key: title.slice(-1) || ' ' }));
              return true;
            }""",
            title,
        )
    )


def _focus_invoice_month_input(frame: Any) -> None:
    for selector in ('input[placeholder="开始月份"]', 'input[placeholder="开始日期"]', 'input[placeholder*="开始"]'):
        try:
            target = frame.locator(selector).first
            target.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            target.click(timeout=XBOT_ELEMENT_TIMEOUT_MS)
            return
        except Exception:
            continue

    focused = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const inputs = Array.from(document.querySelectorAll('input')).filter(isVisible);
          const exact = inputs.find((node) => ['开始月份', '开始日期'].includes(node.placeholder || ''));
          const fuzzy = inputs.find((node) => {
            const placeholder = node.placeholder || '';
            return placeholder.includes('开始') && (placeholder.includes('月') || placeholder.includes('日期'));
          });
          const input = exact || fuzzy;
          if (!input) return false;
          input.scrollIntoView({ block: 'center', inline: 'center' });
          input.focus();
          input.click();
          return true;
        }"""
    )
    if focused:
        return
    _click_visible_text(frame, ("开票月份", "开始月份", "开始日期"), timeout=XBOT_ELEMENT_TIMEOUT_MS)


def _select_invoice_month(page: Page, frame: Any, target_year: int, target_month: int) -> None:
    target_title = f"{target_year}-{target_month:02d}"
    print(f"[invoice] step=month_target value={target_title}", flush=True)
    _focus_invoice_month_input(frame)
    for _ in range(2):
        _click_month_in_picker(page, frame, target_year, target_month)
        if _wait_invoice_month_query_finished(page, frame, target_title, timeout_seconds=5):
            return
    page.wait_for_timeout(500)
    if not _invoice_month_selected(frame, target_title):
        values = _visible_month_values(frame)
        raise RuntimeError(f"Invoice month {target_title} was not selected. Visible month values: {values}")


def _click_month_in_picker(page: Page, frame: Any, target_year: int, target_month: int) -> None:
    last_years: list[int] = []
    for _ in range(20):
        years = _visible_month_picker_years(frame)
        last_years = years
        if target_year in years:
            break
        if len(years) < 2:
            _focus_invoice_month_input(frame)
            page.wait_for_timeout(500)
            continue
        if target_year < min(years):
            _click_month_picker_nav(frame, "prev")
        elif target_year > max(years):
            _click_month_picker_nav(frame, "next")
        else:
            break
        page.wait_for_timeout(500)
    else:
        raise RuntimeError(f"Month picker years were not ready. Current years: {last_years}")

    target_title = f"{target_year}-{target_month:02d}"
    if _click_xbot_month_cell(frame, target_year, target_title):
        return
    if _click_visible_month_cell(frame, target_title):
        return
    raise RuntimeError(f"Could not select invoice month {target_title}.")


def _invoice_month_selected(frame: Any, target_title: str) -> bool:
    values = _visible_month_values(frame)
    return any(target_title in value for value in values)


def _invoice_month_query_finished(frame: Any, target_title: str) -> bool:
    try:
        state = frame.evaluate(
            r"""(targetTitle) => {
              const text = (document.body?.innerText || '').replace(/\s+/g, ' ');
              const hasOpenPicker = Array.from(document.querySelectorAll('.tbVariableLess-picker-dropdown, .ant-picker-dropdown, .tbVariableLess-picker-panel-container, .tbVariableLess-picker-panels'))
                .some((el) => {
                  const rect = el.getBoundingClientRect();
                  const style = window.getComputedStyle(el);
                  return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
                });
              return {
                hasTargetMonth: text.includes(targetTitle),
                hasNoData: text.includes('暂无数据'),
                hasOpenPicker,
              };
            }""",
            target_title,
        )
    except Exception:
        return False
    return bool((state.get("hasTargetMonth") or state.get("hasNoData")) and not state.get("hasOpenPicker"))


def _wait_invoice_month_query_finished(page: Page, frame: Any, target_title: str, timeout_seconds: int) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if _invoice_month_query_finished(frame, target_title):
            return True
        page.wait_for_timeout(300)
    return False


def _visible_month_values(frame: Any) -> list[str]:
    values = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
          const inputValues = Array.from(document.querySelectorAll('input'))
            .filter(isVisible)
            .map((input) => normalize(input.value || input.getAttribute('value') || input.placeholder || ''))
            .filter((value) => /\d{4}-\d{2}|开始月份|结束月份|开票月份/.test(value));
          const bodyMatches = normalize(document.body.innerText || '').match(/\d{4}-\d{2}/g) || [];
          return Array.from(new Set([...inputValues, ...bodyMatches]));
        }"""
    )
    return list(values or [])


def _visible_month_picker_years(frame: Any) -> list[int]:
    years = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const roots = Array.from(document.querySelectorAll('.tbVariableLess-picker-dropdown, .ant-picker-dropdown, .tbVariableLess-picker-panel-container, .tbVariableLess-picker-panels'));
          const visibleRoots = roots.filter(isVisible);
          const scope = visibleRoots[visibleRoots.length - 1] || document;
          const buttons = Array.from(scope.querySelectorAll('button[class*="picker-year-btn"], .tbVariableLess-picker-year-btn, .ant-picker-year-btn'));
          return buttons
            .filter(isVisible)
            .map((button) => parseInt((button.innerText || '').replace(/\D/g, ''), 10))
            .filter((year) => Number.isFinite(year));
        }"""
    )
    return list(years or [])


def _click_month_picker_nav(frame: Any, direction: str) -> None:
    selector = (
        'button[class*="picker-header-super-prev-btn"]'
        if direction == "prev"
        else 'button[class*="picker-header-super-next-btn"]'
    )
    clicked = frame.evaluate(
        """({ selector, direction }) => {
          const isVisible = (el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const buttons = Array.from(document.querySelectorAll(selector)).filter(isVisible);
          const target = direction === 'prev' ? buttons[0] : buttons[buttons.length - 1];
          if (!target) return false;
          target.click();
          return true;
        }""",
        {"selector": selector, "direction": direction},
    )
    if not clicked:
        raise RuntimeError(f"Could not click month picker {direction} year control.")


def _click_xbot_month_cell(frame: Any, target_year: int, target_title: str) -> bool:
    return bool(
        frame.evaluate(
            r"""({ targetYear, targetTitle }) => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, '').trim();
          const roots = Array.from(document.querySelectorAll(
            '.tbVariableLess-picker-dropdown, .ant-picker-dropdown, .tbVariableLess-picker-panel-container, .tbVariableLess-picker-panels'
          )).filter(isVisible);
          const scope = roots[roots.length - 1] || document;
          const panels = Array.from(scope.querySelectorAll(
            '.tbVariableLess-picker-panel, .ant-picker-panel, .tbVariableLess-picker-date-panel'
          )).filter(isVisible);
          for (const panel of panels) {
            const yearButton = panel.querySelector(
              'button[class*="picker-year-btn"], .tbVariableLess-picker-year-btn, .ant-picker-year-btn'
            );
            const yearText = normalize(yearButton?.innerText || yearButton?.textContent || '');
            const panelYear = Number.parseInt(yearText.replace(/\D/g, ''), 10);
            if (Number.isFinite(panelYear) && panelYear !== targetYear) continue;
            const body = panel.querySelector('.tbVariableLess-picker-body, .ant-picker-body') || panel;
            const cell = Array.from(body.querySelectorAll(`td[title*="${targetTitle}"]`)).find(isVisible);
            if (!cell) continue;
            const inner = Array.from(cell.querySelectorAll(
              '.tbVariableLess-picker-cell-inner, .ant-picker-cell-inner, div, span'
            )).find(isVisible);
            const target = inner || cell;
            target.scrollIntoView({ block: 'center', inline: 'center' });
            target.click();
            return true;
          }
          const fallback = Array.from(scope.querySelectorAll(`td[title*="${targetTitle}"]`)).find(isVisible);
          if (!fallback) return false;
          (fallback.querySelector('.tbVariableLess-picker-cell-inner, .ant-picker-cell-inner') || fallback).click();
          return true;
        }""",
            {"targetYear": target_year, "targetTitle": target_title},
        )
    )


def _click_visible_month_cell(frame: Any, target_title: str) -> bool:
    for selector in (
        f'td[title*="{target_title}"] .tbVariableLess-picker-cell-inner',
        f'td[title*="{target_title}"] .ant-picker-cell-inner',
        f'td[title*="{target_title}"]',
    ):
        try:
            cells = frame.locator(selector)
            for index in range(cells.count()):
                cell = cells.nth(index)
                if cell.is_visible():
                    cell.scroll_into_view_if_needed(timeout=XBOT_ELEMENT_TIMEOUT_MS)
                    cell.click(timeout=XBOT_ELEMENT_TIMEOUT_MS, force=True)
                    return True
        except Exception:
            continue
    return bool(
        frame.evaluate(
            """(targetTitle) => {
          const isVisible = (el) => {
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const selector = `td[title*="${targetTitle}"] .tbVariableLess-picker-cell-inner, td[title*="${targetTitle}"] .ant-picker-cell-inner, td[title*="${targetTitle}"]`;
          const cell = Array.from(document.querySelectorAll(selector)).find(isVisible);
          if (!cell) return false;
          cell.click();
          return true;
        }""",
            target_title,
        )
    )


def _billable_amount_summary(frame: Any) -> dict[str, Any]:
    summary = frame.evaluate(
        r"""() => {
          const isVisible = (el) => {
            if (!el) return false;
            const rect = el.getBoundingClientRect();
            const style = window.getComputedStyle(el);
            return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility !== 'hidden';
          };
          const normalize = (value) => (value || '').replace(/\s+/g, ' ').trim();
          const parseMoney = (value) => {
            const normalized = normalize(value).replace(/,/g, '').replace(/[^\d.-]/g, '');
            if (!normalized) return null;
            const parsed = Number.parseFloat(normalized);
            return Number.isFinite(parsed) ? parsed : null;
          };
          const cellText = (cell) => {
            const input = cell.querySelector('input');
            const inputValue = input ? (input.value || input.getAttribute('value') || '') : '';
            return normalize(inputValue || cell.innerText || cell.textContent || '');
          };
          const rows = Array.from(document.querySelectorAll('tr'))
            .filter(isVisible)
            .map((row) => Array.from(row.querySelectorAll('th,td')).filter(isVisible).map(cellText))
            .filter((cells) => cells.length > 0);
          const header = rows.find((cells) => cells.some((text) => text.includes('剩余可开票金额')) || cells.some((text) => text.includes('本次开票金额')));
          if (header) {
            const remainingIndex = header.findIndex((text) => text.includes('剩余可开票金额'));
            const currentIndex = header.findIndex((text) => text.includes('本次开票金额'));
            const monthIndex = header.findIndex((text) => text.includes('月份'));
            const dataRows = rows.filter((cells) => cells !== header && cells.some((text) => /\d{4}-\d{2}/.test(text)));
            for (const cells of dataRows) {
              const remaining = remainingIndex >= 0 ? parseMoney(cells[remainingIndex]) : null;
              const current = currentIndex >= 0 ? parseMoney(cells[currentIndex]) : null;
              const month = monthIndex >= 0 ? cells[monthIndex] : cells.find((text) => /\d{4}-\d{2}/.test(text));
              if ((remaining !== null && remaining > 0) || (current !== null && current > 0)) {
                return { has_billable: true, remaining, current, month, row: cells };
              }
            }
            if (dataRows.length) {
              const cells = dataRows[0];
              return {
                has_billable: false,
                remaining: remainingIndex >= 0 ? parseMoney(cells[remainingIndex]) : null,
                current: currentIndex >= 0 ? parseMoney(cells[currentIndex]) : null,
                month: monthIndex >= 0 ? cells[monthIndex] : cells.find((text) => /\d{4}-\d{2}/.test(text)),
                row: cells,
                reason: '剩余可开票金额为0',
              };
            }
          }
          const amountInput = Array.from(document.querySelectorAll('input'))
            .find((input) => isVisible(input) && /金额合计/.test(input.placeholder || ''));
          if (amountInput) {
            const total = parseMoney(amountInput.value || amountInput.getAttribute('value') || '');
            return { has_billable: total !== null && total > 0, total, reason: total && total > 0 ? null : '金额合计为0' };
          }
          const text = (document.body?.innerText || '').replace(/\s+/g, ' ');
          const match = text.match(/金额合计\s*([0-9,]+(?:\.\d+)?)/);
          const total = match ? parseMoney(match[1]) : null;
          return { has_billable: total !== null && total > 0, total, reason: total === null ? '未读取到可开票金额' : '金额合计为0' };
        }"""
    )
    if not isinstance(summary, dict):
        raise RuntimeError(f"Could not read invoice amount summary: {summary}")
    return summary


def _amount_is_zero(frame: Any) -> bool:
    return not bool(_billable_amount_summary(frame).get("has_billable"))


def _confirm_contact_update_if_present(frame: Any) -> None:
    if _frame_has_any_text(frame, ("联系人信息已修改",)):
        _click_visible_text(frame, ("确 定", "确定"), timeout=XBOT_ELEMENT_TIMEOUT_MS)


def _frame_has_any_text(frame: Any, texts: tuple[str, ...]) -> bool:
    try:
        body = frame.locator("body").inner_text(timeout=3_000)
    except Exception:
        return False
    return any(text in body for text in texts)


def _click_visible_text(target: Any, texts: tuple[str, ...], timeout: int) -> None:
    last_error: Exception | None = None
    for text in texts:
        try:
            locator = target.get_by_text(text, exact=False)
            locator.first.wait_for(state="visible", timeout=timeout)
            for item in locator.all():
                if item.is_visible():
                    item.click()
                    return
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Visible text not found: {texts}") from last_error


def _fill_first_visible_input(
    target: Any,
    value: str,
    *,
    preferred_placeholders: tuple[str, ...] = (),
    preferred_types: tuple[str, ...] = (),
) -> None:
    selectors = []
    selectors.extend(f'input[placeholder*="{placeholder}"]' for placeholder in preferred_placeholders)
    selectors.extend(f'input[type="{input_type}"]' for input_type in preferred_types)
    selectors.append("input")
    last_error: Exception | None = None
    for selector in selectors:
        try:
            locator = target.locator(selector)
            locator.first.wait_for(state="visible", timeout=XBOT_ELEMENT_TIMEOUT_MS)
            for item in locator.all():
                if item.is_visible() and item.is_enabled():
                    item.click()
                    item.fill(value)
                    return
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Visible input not found for value type {preferred_placeholders or preferred_types}") from last_error
