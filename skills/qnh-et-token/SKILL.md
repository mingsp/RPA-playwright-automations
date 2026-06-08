---
name: qnh-et-token
description: Fetch the latest Qian niu hua `_et` cookie token from the `qnh_cookies_data` MySQL table. Use when a QNH, 牵牛花, Meituan QNH, or history absence export task needs an `_et` token for API calls, mtgsig-signed requests, export/download scripts, or migration from Yingdao/XBot code.
---

# QNH ET Token

Use this skill when a task needs the current 牵牛花 `_et` cookie value before calling QNH APIs.

## Source

Read `_et` from MySQL table `qnh_cookies_data`:

- filter: `platform` and `account` are supplied by local environment variables
- order: newest row by `date DESC`
- token field: parse row index 3 as JSON and return `["_et"]`

Required local environment variables:

```text
QNH_ET_DB_HOST
QNH_ET_DB_USER
QNH_ET_DB_PASSWORD
QNH_ET_DB_NAME
QNH_ET_PLATFORM
QNH_ET_ACCOUNT
```

Optional:

```text
QNH_ET_DB_CHARSET
```

## Script

Prefer the bundled script:

```powershell
python skills/qnh-et-token/scripts/get_qnh_et.py --json
```

## Usage Rules

- Treat `_et` as sensitive runtime data. Do not write it to Git-tracked files, docs, logs, screenshots, or chat unless the user explicitly asks to inspect it.
- Use the token only for the current run.
- If the token is missing or invalid, query the latest row again; if still missing, ask the operator to refresh the source cookie record.
- Do not commit real database credentials or server-local config.
