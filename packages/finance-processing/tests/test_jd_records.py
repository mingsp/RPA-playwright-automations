from finance_automation.platforms.jd import (
    _jd_export_failed,
    _jd_export_ready,
    _jd_matching_ready_record,
    _jd_record_download_url,
    _latest_jd_record_id,
)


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


def test_latest_jd_record_id_reads_first_matching_export_row():
    rows = [
        "5821743 3748923_对账单下载_20260524_全部_zznjdcyyl 2026-05-25 15:20:26 下载中",
        "5821529 3748923_对账单下载_20260531_全部_zznjdcyyl 2026-05-25 15:09:44 下载",
        "5812248 3748923_对账单下载_20260524_全部_zznjdcyyl 2026-05-25 08:34:51 下载",
    ]

    assert _latest_jd_record_id(rows, "20260524") == "5821743"


def test_jd_record_download_url_prefers_child_res_url():
    record = {
        "url": "",
        "childUrlList": [
            {"resUrl": "https://example.test/first.zip", "billingName": "first"},
        ],
    }

    assert _jd_record_download_url(record) == "https://example.test/first.zip"


def test_jd_matching_ready_record_uses_target_record_id_when_available():
    records = [
        {
            "id": "old",
            "name": "3748923_对账单下载_20260524_全部_zznjdcyyl",
            "processStatus": 2,
            "processStatusDesc": "下载",
            "childUrlList": [{"resUrl": "https://example.test/old.zip"}],
        },
        {
            "id": "new",
            "name": "3748923_对账单下载_20260524_全部_zznjdcyyl",
            "processStatus": 2,
            "processStatusDesc": "下载",
            "childUrlList": [{"resUrl": "https://example.test/new.zip"}],
        },
    ]

    record = _jd_matching_ready_record(records, "20260524", target_record_id="new")

    assert record is records[1]
