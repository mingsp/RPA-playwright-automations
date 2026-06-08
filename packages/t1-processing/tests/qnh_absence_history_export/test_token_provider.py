from __future__ import annotations

from pathlib import Path

from t1_automation.tasks.qnh_absence_history_export.token_provider import get_et_from_skill


def test_get_et_from_skill_reads_json_token(tmp_path: Path):
    script = tmp_path / "get_qnh_et.py"
    script.write_text(
        "import json\nprint(json.dumps({'ok': True, 'token': 'token-123'}))\n",
        encoding="utf-8",
    )

    assert get_et_from_skill(script) == "token-123"
