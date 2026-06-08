from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if str(PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(PACKAGE_ROOT))

from t1_automation.tasks.qnh_absence_history_export.main import main as run_flow


def main() -> int:
    parser = argparse.ArgumentParser(description="Export QNH historical absence data and import it into MySQL.")
    parser.add_argument("--skip-wait", action="store_true", help="Skip fixed XBot waits; intended only for tests.")
    parser.add_argument("--manifest", default=None, help="Optional manifest JSON path.")
    args = parser.parse_args()

    result = run_flow(skip_wait=args.skip_wait)
    payload = result.to_dict()

    if args.manifest:
        manifest_path = Path(args.manifest)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
