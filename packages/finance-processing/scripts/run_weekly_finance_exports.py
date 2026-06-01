from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from finance_automation.dates import parse_week_start
from finance_automation.paths import default_output_dir
from finance_automation.runner import RunConfig, run_exports


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export weekly finance files from Taobao, JD, and Douyin.")
    parser.add_argument("--platform", choices=("all", "taobao", "jd", "douyin"), default="all")
    parser.add_argument("--week-start", help="Monday of the export week, e.g. 2026-05-18. Defaults to previous Monday.")
    parser.add_argument("--cdp-endpoint", default="http://127.0.0.1:9224")
    parser.add_argument("--output-dir", type=Path, default=default_output_dir())
    parser.add_argument("--download-timeout-seconds", type=int, default=1800)
    parser.add_argument("--continue-on-error", action="store_true", default=True)
    parser.add_argument("--fail-fast", action="store_true", help="Stop after the first platform submit failure.")
    parser.add_argument("--close-browser", action="store_true", help="Close the remote Chrome after the run.")
    parser.add_argument("--no-auto-launch-browser", action="store_true", help="Do not start Chrome automatically when CDP is unavailable.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = RunConfig(
        cdp_endpoint=args.cdp_endpoint,
        output_dir=args.output_dir,
        platform=args.platform,
        week_start=parse_week_start(args.week_start) if args.week_start else None,
        download_timeout_seconds=args.download_timeout_seconds,
        continue_on_error=args.continue_on_error and not args.fail_fast,
        close_browser=args.close_browser,
        auto_launch_browser=not args.no_auto_launch_browser,
    )
    manifest = run_exports(config)
    print(json.dumps(json.loads(Path(config.output_dir / "exports" / f"{manifest.week_start}_{manifest.week_end}" / "manifest.json").read_text(encoding="utf-8")), ensure_ascii=False, indent=2))
    return 0 if manifest.status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
