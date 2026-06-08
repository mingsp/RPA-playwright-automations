from __future__ import annotations

import argparse
import json
import os
import sys

import pymysql


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None or value == "":
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def fetch_qnh_et(
    host: str,
    user: str,
    password: str,
    database: str,
    platform: str,
    account: str,
    charset: str = "utf8mb4",
) -> str | None:
    connection = pymysql.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        charset=charset,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT *
                FROM `qnh_cookies_data`
                WHERE `platform` = %s AND `account` = %s
                ORDER BY `date` DESC
                LIMIT 1
                """,
                (platform, account),
            )
            result = cursor.fetchone()
            if not result:
                return None
            cookie_json = json.loads(result[3])
            return cookie_json.get("_et")
    finally:
        connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch latest QNH _et token from MySQL.")
    parser.add_argument("--host", default=None)
    parser.add_argument("--user", default=None)
    parser.add_argument("--password", default=None)
    parser.add_argument("--database", default=None)
    parser.add_argument("--charset", default=None)
    parser.add_argument("--platform", default=None)
    parser.add_argument("--account", default=None)
    parser.add_argument("--json", action="store_true", help="Emit a JSON object instead of the raw token.")
    args = parser.parse_args()

    try:
        token = fetch_qnh_et(
            host=args.host or _env("QNH_ET_DB_HOST"),
            user=args.user or _env("QNH_ET_DB_USER"),
            password=args.password or _env("QNH_ET_DB_PASSWORD"),
            database=args.database or _env("QNH_ET_DB_NAME"),
            charset=args.charset or os.environ.get("QNH_ET_DB_CHARSET", "utf8mb4"),
            platform=args.platform or _env("QNH_ET_PLATFORM"),
            account=args.account or _env("QNH_ET_ACCOUNT"),
        )
    except Exception as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not token:
        if args.json:
            print(json.dumps({"ok": False, "token": None, "error": "token not found"}, ensure_ascii=False))
        else:
            print("ERROR: token not found", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({"ok": True, "token": token}, ensure_ascii=False))
    else:
        print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
