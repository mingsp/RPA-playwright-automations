from datetime import date

from finance_automation.paths import DeliveryPaths


def test_delivery_paths_use_week_folder_and_one_file_per_platform(tmp_path):
    paths = DeliveryPaths(tmp_path, date(2026, 5, 18), date(2026, 5, 24))

    assert paths.week_dir == tmp_path / "exports" / "2026-05-18_2026-05-24"
    assert paths.final_file("taobao", ".xlsx").name == "taobao_flash_2026-05-18_2026-05-24.xlsx"
    assert paths.final_file("jd", ".xlsx").name == "jd_seconds_2026-05-18_2026-05-24.xlsx"
    assert paths.final_file("douyin", ".xlsx").name == "douyin_laike_2026-05-18_2026-05-24.xlsx"
