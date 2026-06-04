# Weekly Export Task

Business task id: `finance-weekly-export`

This is the first completed finance migration. It exports weekly billing files for Taobao Flash, JD Seconds, and Douyin Laike.

The current runnable entrypoint remains:

```text
scripts/run_weekly_finance_exports.py
```

This directory marks the task boundary for future maintenance. New weekly-export-only logic should be placed here; shared logic that is reused by at least two finance tasks can be promoted to `finance_automation/common/`.

## Production Readiness

Can go production now: **yes, after production config is present on the Worker**.

This task has already passed local and platform-style validation for Taobao Flash, JD Seconds, Douyin Laike, artifact upload, and DingTalk delivery. The registry is enabled.

Production config to replace or confirm:

| Config | Purpose | Production note |
| --- | --- | --- |
| Chrome/CDP profile | Holds Taobao, JD, and Douyin merchant login state. | Use the stable Worker Chrome profile, not a fresh profile. |
| `SPANAI_DOUYIN_GROUP_ID` | Douyin Laike business group id. | Must be set in ignored Worker env/config. |
| `SPANAI_FINANCE_OUTPUT_DIR` | Optional output root. | Set only if production artifacts should be outside package-local `outputs`. |
| DingTalk delivery config | Sends final files to the finance group. | Use the verified production target; never copy XBot historical group ids. |
| Platform Worker env | Runtime env and local delivery secrets. | Restart Worker after env changes. |

Before enabling or changing production:

- Confirm all three merchant accounts are logged in on the trusted Worker Chrome profile.
- Confirm registry resource locks still cover `chrome-profile:default`, Taobao, JD, Douyin, and `output:finance-weekly`.
- Run a small smoke test or watched weekly run after changing credentials, Chrome profile, delivery config, or Worker code.
- Keep generated files, logs, cookies, and delivery secrets out of GitHub.

Known production gaps: none currently known for the validated weekly-export flow. New platform, delivery, or account changes still require smoke validation.

## Reuse Notes

- Task skill: `skills/task-skills/finance-weekly-export/SKILL.md`
- Registry: `registry/finance/weekly-billing/finance-weekly-export.yaml`
- This branch only has a concise task README for the weekly export task; a full migration record should be backfilled before the next major weekly-export change.
