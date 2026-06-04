from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pymysql

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from finance_automation.tasks.profit_loss_all_channel_ingest.definition import ALL_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_by_channel_ingest.definition import BY_CHANNEL_DEFINITION
from finance_automation.tasks.profit_loss_ingest_common import build_create_table_sql


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create local MySQL test database for QNH profit loss ingest tasks.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--user", default=os.environ.get("SPANAI_TEST_MYSQL_ADMIN_USER", ""))
    parser.add_argument("--password", default=os.environ.get("SPANAI_TEST_MYSQL_ADMIN_PASSWORD", ""))
    parser.add_argument("--database", default="spanai_qnh_test")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    conn = pymysql.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        charset="utf8mb4",
        autocommit=True,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{args.database}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.execute(f"USE `{args.database}`")
            cursor.execute(build_create_table_sql(BY_CHANNEL_DEFINITION))
            cursor.execute(build_create_table_sql(ALL_CHANNEL_DEFINITION))
        print(f"Created or verified test database: {args.database}")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
