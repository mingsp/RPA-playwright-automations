from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from finance_automation.paths import default_output_dir
from finance_automation.tasks.taobao_eleme_invoice.runner import InvoiceRunConfig, run_invoice

DEFAULT_ENV_FILE = PROJECT_ROOT / "runtime" / "local" / "taobao_eleme_invoice.env"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Submit Taobao/Eleme monthly finance invoices.")
    parser.add_argument("--cdp-endpoint", default="http://127.0.0.1:9224")
    parser.add_argument("--output-dir", type=Path, default=default_output_dir())
    parser.add_argument(
        "--env-file",
        type=Path,
        default=DEFAULT_ENV_FILE,
        help="Local ignored env file. Existing process environment variables take precedence.",
    )
    parser.add_argument(
        "--run-date",
        help="Anchor date used to calculate the previous invoice month, e.g. 2026-06-15.",
    )
    parser.add_argument("--target-year", type=int, help="Explicit invoice year, e.g. 2026.")
    parser.add_argument("--target-month", type=int, help="Explicit invoice month, 1-12.")
    parser.add_argument("--close-browser", action="store_true", help="Close the remote browser after the run.")
    parser.add_argument(
        "--auto-launch-browser",
        dest="auto_launch_browser",
        action="store_true",
        help="Start Chrome automatically when CDP is unavailable.",
    )
    parser.add_argument(
        "--no-auto-launch-browser",
        dest="auto_launch_browser",
        action="store_false",
        help="Do not start Chrome automatically when CDP is unavailable. This is the default.",
    )
    parser.set_defaults(auto_launch_browser=False)
    parser.add_argument(
        "--auto-login",
        action="store_true",
        help="Replay the XBot account-switch flow. Default is manual logged-in browser mode.",
    )
    return parser.parse_args()


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise RuntimeError(f"Invalid env file line {line_number}: expected KEY=VALUE")
        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            raise RuntimeError(f"Invalid env file line {line_number}: empty key")
        os.environ.setdefault(key, _strip_env_quotes(value.strip()))


def _strip_env_quotes(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def main() -> int:
    args = parse_args()
    load_env_file(args.env_file)
    config = InvoiceRunConfig.from_env(
        output_dir=args.output_dir,
        run_date=date.fromisoformat(args.run_date) if args.run_date else None,
        target_year=args.target_year,
        target_month=args.target_month,
        cdp_endpoint=args.cdp_endpoint,
        auto_launch_browser=args.auto_launch_browser,
        close_browser=args.close_browser,
        login_mode="auto" if args.auto_login else "manual",
    )
    manifest = run_invoice(config)
    manifest_path = (
        Path(manifest.output_dir)
        / "manifest.json"
    )
    print(json.dumps(json.loads(manifest_path.read_text(encoding="utf-8")), ensure_ascii=False, indent=2))
    return 0 if manifest.status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
