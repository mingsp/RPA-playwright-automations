from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from finance_automation.tasks.delivery_fee_export.runner import config_from_env, config_from_file, run_delivery_fee_export


DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "finance_automation"
    / "tasks"
    / "delivery_fee_export"
    / "config.local.json"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export Meituan delivery fee data and optionally deliver it.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH if DEFAULT_CONFIG_PATH.exists() else None)
    parser.add_argument("--output-root", type=Path, default=None)
    parser.add_argument("--run-date", type=date.fromisoformat, default=None, help="YYYY-MM-DD, used for controlled tests.")
    parser.add_argument("--deliver", action="store_true", help="Send the generated workbook to the configured DingTalk route.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.config:
        config = config_from_file(
            args.config,
            output_root=args.output_root,
            run_date=args.run_date,
            delivery_enabled=args.deliver,
        )
    else:
        config = config_from_env(output_root=args.output_root, run_date=args.run_date, delivery_enabled=args.deliver)
    manifest = run_delivery_fee_export(config)
    manifest_path = Path(manifest.output_file).with_suffix(".manifest.json")
    manifest.write(manifest_path)
    print(json.dumps({"status": manifest.status, "manifest": str(manifest_path)}, ensure_ascii=False))
    return 0 if manifest.status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
