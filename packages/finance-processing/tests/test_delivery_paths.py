from datetime import date
from pathlib import Path

from finance_automation.paths import DEFAULT_OUTPUT_DIR, DeliveryPaths, default_output_dir


def test_delivery_paths_use_week_folder_and_one_file_per_platform(tmp_path):
    paths = DeliveryPaths(tmp_path, date(2026, 5, 18), date(2026, 5, 24))

    assert paths.week_dir == tmp_path / "exports" / "2026-05-18_2026-05-24"
    assert paths.final_file("taobao", ".xlsx").name == "taobao_flash_2026-05-18_2026-05-24.xlsx"
    assert paths.final_file("jd", ".xlsx").name == "jd_seconds_2026-05-18_2026-05-24.xlsx"
    assert paths.final_file("douyin", ".xlsx").name == "douyin_laike_2026-05-18_2026-05-24.xlsx"


def test_default_output_dir_uses_package_outputs_without_env(monkeypatch):
    monkeypatch.delenv("SPANAI_FINANCE_OUTPUT_DIR", raising=False)

    assert default_output_dir() == DEFAULT_OUTPUT_DIR


def test_default_output_dir_can_be_configured_by_env(monkeypatch, tmp_path):
    monkeypatch.setenv("SPANAI_FINANCE_OUTPUT_DIR", str(tmp_path))

    assert default_output_dir() == Path(tmp_path)
