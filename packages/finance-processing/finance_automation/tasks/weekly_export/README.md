# Weekly Export Task

Business task id: `finance-weekly-export`

This is the first completed finance migration. It exports weekly billing files for Taobao Flash, JD Seconds, and Douyin Laike.

The current runnable entrypoint remains:

```text
scripts/run_weekly_finance_exports.py
```

This directory marks the task boundary for future maintenance. New weekly-export-only logic should be placed here; shared logic that is reused by at least two finance tasks can be promoted to `finance_automation/common/`.

## Reuse Notes

- Task skill: `skills/task-skills/finance-weekly-export/SKILL.md`
- Registry: `registry/finance/weekly-billing/finance-weekly-export.yaml`
- This branch only has a concise task README for the weekly export task; a full migration record should be backfilled before the next major weekly-export change.
