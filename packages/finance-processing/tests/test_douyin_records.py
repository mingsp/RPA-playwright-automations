from finance_automation.platforms.douyin import (
    _douyin_capacity_allows_new_export,
    _douyin_export_limit_reached,
    _douyin_matching_ready_record,
    _douyin_record_download_url,
    _douyin_records_to_delete_count,
)


def test_douyin_record_download_url_reads_file_url():
    record = {
        "download_id": "7643733593763612710",
        "file_name": "账单_2026-05-18_2026-05-24.xlsx",
        "file_url": "https://example.test/douyin.xlsx",
        "status": 2,
    }

    assert _douyin_record_download_url(record) == "https://example.test/douyin.xlsx"


def test_douyin_matching_ready_record_prefers_target_download_id():
    records = [
        {
            "download_id": "old",
            "file_name": "账单_2026-05-18_2026-05-24.xlsx",
            "file_url": "https://example.test/old.xlsx",
            "status": 2,
        },
        {
            "download_id": "new",
            "file_name": "账单_2026-05-18_2026-05-24.xlsx",
            "file_url": "https://example.test/new.xlsx",
            "status": 2,
        },
    ]

    record = _douyin_matching_ready_record(
        records,
        "账单_2026-05-18_2026-05-24.xlsx",
        target_download_id="new",
    )

    assert record is records[1]


def test_douyin_records_to_delete_count_keeps_room_for_new_exports():
    records = [{"download_id": str(index)} for index in range(30)]

    assert _douyin_records_to_delete_count(records, target_count=25) == 5
    assert _douyin_records_to_delete_count(records[:24], target_count=25) == 0


def test_douyin_capacity_allows_new_export_below_hard_limit():
    assert _douyin_capacity_allows_new_export([{} for _ in range(27)]) is True
    assert _douyin_capacity_allows_new_export([{} for _ in range(30)]) is False


def test_douyin_export_limit_reached_detects_platform_limit_message():
    payload = {
        "status_code": 224000002,
        "status_msg": "最多仅支持30个待下载文件，请删除部分历史文件后重试",
    }

    assert _douyin_export_limit_reached(payload) is True
    assert _douyin_export_limit_reached({"status_code": 0}) is False
