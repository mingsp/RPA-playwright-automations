from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


def default_qnh_et_skill_script() -> Path:
    override = os.environ.get("QNH_ET_TOKEN_SKILL_PATH")
    if override:
        return Path(override) / "scripts" / "get_qnh_et.py"

    current = Path(__file__).resolve()
    for parent in current.parents:
        candidate = parent / "skills" / "qnh-et-token" / "scripts" / "get_qnh_et.py"
        if candidate.exists():
            return candidate

    return Path("skills") / "qnh-et-token" / "scripts" / "get_qnh_et.py"


def get_et_from_skill(script_path: Path | None = None) -> str | None:
    script = script_path or default_qnh_et_skill_script()
    if not script.exists():
        raise FileNotFoundError(f"qnh-et-token skill script not found: {script}")

    completed = subprocess.run(
        [sys.executable, str(script), "--json"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if completed.returncode != 0:
        message = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(f"qnh-et-token skill failed: {message}")

    payload = json.loads(completed.stdout)
    if not payload.get("ok"):
        raise RuntimeError(payload.get("error") or "qnh-et-token skill returned no token")

    token = payload.get("token")
    return token if isinstance(token, str) and token else None
