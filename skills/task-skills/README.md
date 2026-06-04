# Task-Level Migration Skills

This directory stores reusable task-level skills extracted from completed SpanAI RPA migrations.

Use order for a new migration:

1. Load the main `xbot-playwright-migration` skill.
2. Check whether a similar completed task exists here.
3. Read the matching task-level `SKILL.md` for business-specific patterns, pitfalls, tests, and production gaps.
4. Migrate the new task from its own XBot gold standard, not by blindly copying an old task.

When 3-5 task-level skills accumulate, summarize the shared rules back into `skills/xbot-playwright-migration`.

Production handoff for completed finance pure-script tasks is summarized in `docs/tasks/finance/settlement/finance-pure-script-production-readiness.md`. Each task skill should say whether the task is directly production-ready and what production config must be replaced.

## Current Task Skills

| Task skill | Use when |
| --- | --- |
| `finance-weekly-export` | Migrating or reviewing weekly Taobao/JD/Douyin finance file export tasks. |
| `finance-taobao-eleme-invoice` | Migrating or reviewing Taobao/Eleme monthly finance invoice automation tasks. |
| `finance-delivery-fee-export` | Migrating or reviewing pure-script Meituan delivery fee export tasks. |
| `finance-cost-price-export` | Migrating or reviewing pure-script Meituan cost price export tasks. |
| `finance-profit-loss-by-channel-ingest` | Migrating or reviewing QNH profit loss by-channel database ingest tasks. |
| `finance-profit-loss-all-channel-ingest` | Migrating or reviewing QNH profit loss all-channel database ingest tasks. |
