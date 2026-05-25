from finance_automation.platforms.jd import _jd_export_failed, _jd_export_ready


def test_jd_export_failure_ignores_filter_text_payment_failed():
    rows = [
        "全部 付款成功 待付款 付款失败 账单时间 账期时间",
        "5820621 3748923_对账单下载_20260524_全部_zznjdcyyl 2026-05-25 14:32:33 下载",
    ]

    assert _jd_export_failed(rows, "20260524") is False
    assert _jd_export_ready(rows, "20260524") is True


def test_jd_export_failure_detects_failed_export_record():
    rows = [
        "5820621 3748923_对账单下载_20260524_全部_zznjdcyyl 2026-05-25 14:32:33 导出失败",
    ]

    assert _jd_export_failed(rows, "20260524") is True
    assert _jd_export_ready(rows, "20260524") is False
