---
name: finance-profit-loss-by-channel-ingest
description: Use when migrating, reviewing, testing, or productionizing QNH profit loss by-channel database ingest tasks from Yingdao/XBot pure-script packages.
---

# Finance Profit Loss By Channel Ingest

## Overview

This task is a pure-script XBot migration. Do not build browser automation unless the current XBot package proves a real page workflow. Preserve the Python/API/database business logic, isolate secrets, and package it as a platform task.

## Gold Standard Facts

| Item | Rule |
| --- | --- |
| Task id | `finance-profit-loss-by-channel-ingest` |
| Task directory | `packages/finance-processing/finance_automation/tasks/profit_loss_by_channel_ingest` |
| Runner | `packages/finance-processing/scripts/run_profit_loss_by_channel_ingest.py` |
| Registry | `registry/finance/settlement/finance-profit-loss-by-channel-ingest.yaml` |
| Auth source | Prefer `qnh_api.et`; otherwise read `_et` from the configured cookie database. Do not require QNH browser login. |
| Window | Rolling 33 days, ending yesterday, processed from old to new. |
| Scope | `poitype` 0 and 1, mapped to headquarters and franchise scopes. |
| API view | `financial_analysis_poi_tab_channel_table_new_v1` |
| Channels | `100`, `200`, `300` |
| Idempotency | Replace by `date + poitype` after data fetch succeeds; unique business key is `store_name + channel_name + date`. |

## Non-Negotiables

- Read `.flow.json`, the QNH cookie package, and `write_database.py` before editing code.
- Treat short windows as smoke tests only. `--target-date` is for single-date repair, not scheduled runs.
- Standard 33-day runs must wait at least 3 seconds between dates; too-fast smoke pacing can trigger QNH `403 Forbidden`.
- Do not commit cookie DB details, `_et`, database credentials, mtgsig URL, local paths, or real outputs.
- If `2026-06-03`-style by-channel API returns zero rows, record it as a successful empty scope unless the business owner says rows are expected.

## Validation

Required before handoff:

- Unit tests for date window, short-window rejection, pacing guard, table SQL, row mapping, and API failure.
- Local MySQL idempotency test when database access is available.
- Production-window test against a local or staging database before production DB use.

Known validation evidence:

- `2026-06-04`: Local production-window test covered `2026-05-02` to `2026-06-03`, inserted 4,287 rows, failed scopes 0.
- `2026-06-04`: Full tests passed with `79 passed, 1 skipped`.

## Production Gaps

- Production DB write has not been accepted yet; local test DB only.
- Registry remains disabled until schedule time, Worker assignment, retry policy, and alert route are approved.
- Finance/data owners still need to approve row-count expectations and downstream query checks.

## Common Mistakes

| Mistake | Fix |
| --- | --- |
| Running with `days=1` and calling it production-ready. | Reject short windows unless `--target-date` repair is explicit. |
| Reducing delays to speed up the 33-day run. | Keep XBot-style pacing; standard window requires at least 3 seconds between dates. |
| Trying to log into QNH in Chrome. | Read `_et` from the configured cookie source; this task is API/database driven. |
| Deleting existing rows before API fetch succeeds. | Fetch first, then transactionally replace the scope. |
