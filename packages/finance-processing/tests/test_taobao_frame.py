from finance_automation.platforms.taobao import _settlement_frame


class FakeFrame:
    def __init__(self, url: str) -> None:
        self.url = url


class FakePage:
    def __init__(self) -> None:
        self.frames = [
            FakeFrame("https://example.com/other"),
            FakeFrame("https://ms.ele.me/app/tbsg-merchant/eb_settlement_bill/#/billV3"),
        ]

    def wait_for_timeout(self, _milliseconds: int) -> None:
        pass


def test_settlement_frame_prefers_taobao_bill_iframe():
    page = FakePage()

    frame = _settlement_frame(page, timeout_seconds=1)

    assert "eb_settlement_bill" in frame.url
