---
name: finance-weekly-export
description: Use when migrating, reviewing, testing, or productionizing weekly Taobao Flash, JD Seconds, and Douyin Laike finance export tasks.
---

# Finance Weekly Export

## Overview

This is the first completed finance browser automation task. It uses logged-in merchant backends and a trusted local Chrome profile to export one weekly finance file per platform, then deliver the files.

## Gold Standard Facts

| Item | Rule |
| --- | --- |
| Task id | `finance-weekly-export` |
| Task directory | `packages/finance-processing/finance_automation/tasks/weekly_export` |
| Runner | `packages/finance-processing/scripts/run_weekly_finance_exports.py` |
| Registry | `registry/finance/weekly-billing/finance-weekly-export.yaml` |
| Schedule | Monday 09:00; export previous Monday to Sunday. |
| Platforms | Taobao Flash, JD Seconds, Douyin Laike. |
| Output | Three delivered files, one per platform. |
| Taobao post-processing | Keep only the required business sheets from the exported workbook. |

## Non-Negotiables

- Use the XBot gold standard for platform steps before changing selectors.
- Reuse the trusted local Chrome profile for merchant login state; do not force server-side Chrome for visible merchant workflows.
- For large exports, submit first and poll/collect later; do not duplicate remote export jobs.
- Do not reuse DingTalk targets found inside XBot packages.

## Validation

- Browser run must prove all three platforms export the correct weekly range.
- Delivery is not complete until the target group receives the files.
- Manifest and task status must distinguish export success from delivery success.

## Production Gaps

- This branch only has a concise task README; a full task migration record should be backfilled under `docs/tasks/finance/weekly-billing/`.
- Future changes should keep platform-specific pitfalls in the long-term pitfall ledger and task skill.

## Common Mistakes

| Mistake | Fix |
| --- | --- |
| Trusting visible date inputs only. | Validate request payload, export record, and downloaded file. |
| Waiting on one platform before submitting others. | Submit independent exports first, then collect. |
| Polling the wrong page. | After export submission, poll the download or export-record view that can actually change. |
