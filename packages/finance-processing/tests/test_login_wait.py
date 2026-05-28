import pytest


class FakeBodyLocator:
    def __init__(self, page):
        self.page = page

    def inner_text(self, timeout=0):
        return self.page.text


class FakePage:
    url = "https://example.com/login"

    def __init__(self):
        self.text = "扫码登录 验证码 密码"
        self.waits = 0

    def locator(self, selector):
        assert selector == "body"
        return FakeBodyLocator(self)

    def wait_for_timeout(self, _milliseconds):
        self.waits += 1
        if self.waits == 2:
            self.text = "账单下载 导出"


def test_wait_for_manual_login_keeps_page_open_until_ready():
    from finance_automation.ui import wait_for_manual_login

    page = FakePage()

    def ready():
        return "账单下载" in page.text

    wait_for_manual_login(page, "测试平台", ready, timeout_seconds=5, poll_interval_seconds=0)

    assert page.waits == 2


def test_wait_for_manual_login_times_out_with_clear_message():
    from finance_automation.ui import wait_for_manual_login

    page = FakePage()

    with pytest.raises(RuntimeError, match="测试平台.*登录"):
        wait_for_manual_login(page, "测试平台", lambda: False, timeout_seconds=0, poll_interval_seconds=0)


def test_douyin_urls_use_configured_group_id(monkeypatch):
    from finance_automation.platforms import douyin

    monkeypatch.setenv("SPANAI_DOUYIN_GROUP_ID", "configured-group")

    assert douyin._douyin_url(douyin.DOUYIN_FINANCE_URL).endswith("?groupid=configured-group")


def test_douyin_missing_group_id_fails_with_clear_message(monkeypatch):
    from finance_automation.platforms import douyin

    monkeypatch.delenv("SPANAI_DOUYIN_GROUP_ID", raising=False)

    with pytest.raises(RuntimeError, match="SPANAI_DOUYIN_GROUP_ID"):
        douyin._douyin_url(douyin.DOUYIN_FINANCE_URL)


def test_douyin_login_redirect_is_sent_back_to_finance_page(monkeypatch):
    from finance_automation.platforms import douyin

    class DouyinPage:
        def __init__(self):
            self.url = "https://life.douyin.com/p/home"
            self.goto_calls = []
            self.waits = []

        def goto(self, url, wait_until=None, timeout=None):
            self.url = url
            self.goto_calls.append(url)

        def wait_for_timeout(self, milliseconds):
            self.waits.append(milliseconds)

    page = DouyinPage()
    ready_states = iter([False, False, True])

    monkeypatch.setenv("SPANAI_DOUYIN_GROUP_ID", "configured-group")
    monkeypatch.setattr(douyin, "_remove_douyin_skeleton", lambda _page: None)
    monkeypatch.setattr(douyin, "_douyin_finance_ready", lambda _page: next(ready_states))
    monkeypatch.setattr(douyin, "_douyin_logged_in", lambda _page: True)
    monkeypatch.setattr(douyin, "wait_for_manual_login", lambda _page, _name, ready: ready())

    douyin._ensure_douyin_finance_page(page)

    assert page.goto_calls == ["https://life.douyin.com/p/finance/transaction-bills?groupid=configured-group"]
