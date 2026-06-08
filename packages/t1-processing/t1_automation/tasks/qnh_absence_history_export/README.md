# QNH Absence History Export Migration

Status: Implemented from confirmed Gold Standard SOP.

## Task Scope

- Business domain: t1
- Platform: Qian niu hua
- Task: export historical absence data by range, download result, and import into database
- Source XBot package: keep locally under `source_materials/xbot_package/`
- Video: keep locally under `source_materials/video/`
- Browser: not required for the migrated runtime; the task reads the latest `_et` through the `qnh-et-token` skill.
- Download directory: configured by `QNH_ABSENCE_DOWNLOAD_DIR`.

## Gold Standard Sequence

The migrated runner preserves the confirmed XBot order:

1. Read the latest Qian niu hua `_et` cookie through `skills/qnh-et-token`.
2. Submit historical absence exports for every eligible store.
3. Wait 60 seconds.
4. Query export tasks, download matching Excel files, validate store names, and import data.
5. Wait 2 seconds.
6. Submit exports again for stores that are not already successfully imported.
7. Wait 60 seconds.
8. Download and import matching results again.

## Commands

Install dependencies:

```powershell
python -m pip install -r packages/t1-processing/requirements.txt
```

Run tests:

```powershell
cd packages/t1-processing
python -m pytest -q tests/qnh_absence_history_export
```

Run the real task:

```powershell
cd packages/t1-processing
python scripts/run_qnh_absence_history_export.py --manifest outputs/qnh_absence_history_export/manifest.json
```

Required local environment variables:

```text
QNH_ET_DB_HOST
QNH_ET_DB_USER
QNH_ET_DB_PASSWORD
QNH_ET_DB_NAME
QNH_ABSENCE_DB_HOST
QNH_ABSENCE_DB_USER
QNH_ABSENCE_DB_PASSWORD
QNH_ABSENCE_DB_NAME
QNH_ABSENCE_DOWNLOAD_DIR
QNH_MTGSIG_URL
```

`--skip-wait` exists only for controlled development checks. Do not use it for production-equivalent runs because the XBot flow requires fixed waits.

## Verification

- `python -m pytest -q tests/qnh_absence_history_export`: 7 passed.
- `python -m compileall -q t1_automation scripts`: passed.

The real task was not executed during implementation because it submits live exports and writes to the configured database.

Do not commit real XBot packages, videos, screenshots, downloaded files, database data, logs, credentials, local paths, or environment files.
