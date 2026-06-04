from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from finance_automation.tasks.profit_loss_all_channel_ingest.definition import ALL_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_ingest_common import (
    config_from_env,
    config_from_file,
    manifest_path,
    run_profit_loss_ingest,
)


DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parents[1]
    / "finance_automation"
    / "tasks"
    / "profit_loss_all_channel_ingest"
    / "config.local.json"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest QNH profit loss all-channel data into MySQL.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH if DEFAULT_CONFIG_PATH.exists() else None)
    parser.add_argument("--output-root", type=Path, default=None)
    parser.add_argument("--run-date", type=date.fromisoformat, default=None, help="YYYY-MM-DD, controls relative date range.")
    parser.add_argument("--target-date", type=date.fromisoformat, default=None, help="YYYY-MM-DD, ingest only this date.")
    parser.add_argument("--days", type=int, default=None, help="Number of days ending at run-date minus one day.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.config:
        config = config_from_file(
            args.config,
            output_root=args.output_root,
            run_date=args.run_date,
            target_date=args.target_date,
            days=args.days,
        )
    else:
        config = config_from_env(
            output_root=args.output_root,
            run_date=args.run_date,
            target_date=args.target_date,
            days=args.days,
        )
    manifest = run_profit_loss_ingest(config, ALL_CHANNEL_DEFINITION)
    path = manifest_path(config.output_root, ALL_CHANNEL_DEFINITION.task_id, manifest.dates)
    manifest.write(path)
    print(json.dumps({"status": manifest.status, "manifest": str(path)}, ensure_ascii=False))
    return 0 if manifest.status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
