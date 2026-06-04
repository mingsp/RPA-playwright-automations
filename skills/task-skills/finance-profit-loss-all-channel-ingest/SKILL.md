---
name: finance-profit-loss-all-channel-ingest
description: Use when migrating, reviewing, testing, or productionizing QNH profit loss all-channel database ingest tasks from Yingdao/XBot pure-script packages.
---

# Finance Profit Loss All Channel Ingest

## Overview

This task is a pure-script XBot migration. The correct migration is to preserve the Python/API/database workflow, add clean configuration and tests, and prepare platform registration. It should not become a browser automation task.

## Gold Standard Facts

| Item | Rule |
| --- | --- |
| Task id | `finance-profit-loss-all-channel-ingest` |
| Task directory | `packages/finance-processing/finance_automation/tasks/profit_loss_all_channel_ingest` |
| Runner | `packages/finance-processing/scripts/run_profit_loss_all_channel_ingest.py` |
| Registry | `registry/finance/settlement/finance-profit-loss-all-channel-ingest.yaml` |
| Auth source | Prefer `qnh_api.et`; otherwise read `_et` from the configured cookie database. Do not require QNH browser login. |
| Window | Rolling 33 days, ending yesterday, processed from old to new. |
| Scope | `poitype` 0 and 1, mapped to headquarters and franchise scopes. |
| API view | `financial_analysis_poi_tab_table_new_v1` |
| Channels | No channel filter; all-channel table. |
| Idempotency | Replace by `date + poitype` after data fetch succeeds; unique business key is `store_name + date`. |

## Non-Negotiables

- Read `.flow.json`, the QNH cookie package, and `write_database.py` before editing code.
- Keep this as a pure-script task unless the current XBot package proves page operations.
- Treat short windows as smoke tests only. `--target-date` is for single-date repair, not scheduled runs.
- Standard 33-day runs must wait at least 3 seconds between dates; too-fast smoke pacing can trigger QNH `403 Forbidden`.
- Do not commit cookie DB details, `_et`, database credentials, mtgsig URL, local paths, or real outputs.

## Validation

Required before handoff:

- Unit tests for date window, short-window rejection, pacing guard, table SQL, row mapping, and API failure.
- Local MySQL idempotency test when database access is available.
- Production-window test against a local or staging database before production DB use.

Known validation evidence:

- `2026-06-04`: Local production-window test covered `2026-05-02` to `2026-06-03`, inserted 1,488 rows, failed scopes 0.
- `2026-06-04`: Full tests passed with `79 passed, 1 skipped`.

## Production Gaps

Current conclusion: implementation is complete and a 33-day production-window run passed against the local test database, but repository defaults are not directly production-ready.

Before production:

1. Create ignored task config or Worker config for this task.
2. Replace target production database `host`, `port`, `user`, `password`, `database`, and `charset`; confirm table permissions, backup, rollback, and retention policy.
3. Configure QNH API access through `mtgsig_url` plus either `qnh_api.et` or a production cookie-store database source.
4. Keep the scheduled command on the standard 33-day window. Do not use `--target-date` except approved single-date repair.
5. Keep `date_delay_seconds >= 3` for standard-window runs.
6. Enable registry only after daily schedule time, Worker assignment, retry policy, and alert route are approved.
7. Validate manifest totals, database row counts, downstream queries, and finance/data owner signoff.

## Common Mistakes

| Mistake | Fix |
| --- | --- |
| Running with `days=1` and calling it production-ready. | Reject short windows unless `--target-date` repair is explicit. |
| Reducing delays to speed up the 33-day run. | Keep XBot-style pacing; standard window requires at least 3 seconds between dates. |
| Reusing by-channel channel filters. | All-channel API uses no channel filter. |
| Deleting existing rows before API fetch succeeds. | Fetch first, then transactionally replace the scope. |
