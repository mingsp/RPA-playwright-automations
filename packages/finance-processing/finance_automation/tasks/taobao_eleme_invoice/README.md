# Taobao/Eleme Finance Invoice Task

Business task id: `finance-taobao-eleme-invoice`

This task is reserved for the Taobao/Eleme finance invoice migration. It belongs to the finance domain and the `invoice` folder.

## Business Purpose

This automation migrates the existing Yingdao/XBot finance invoice workflow into Playwright. It submits monthly Taobao/Eleme invoice applications for the previous calendar month, using the total account for invoice submission and switching back to the personal work account at the end.

## Current Status

- Status: Playwright script implemented and real browser validation completed for the invoice business flow
- Registry: `registry/finance/invoice/finance-taobao-eleme-invoice.yaml`
- Default registry state: disabled until platform integration and strict production acceptance are completed
- Source material folder: `source_materials/`

Validated business behavior:

- The task can switch to the total account when the trusted Chrome profile is already in a usable state.
- It processes all three invoice projects: technical service fee, store promotion fee, and call-order/value-added service.
- It selects digital electronic ordinary invoice only.
- It enables invoice remark.
- It routes Baoji invoice titles to the Baoji email config and all other titles to the default email config.
- It skips "no data" and zero remaining invoice amount without submitting.
- A historical month with invoiceable amount was submitted successfully and delivered by email in local validation.

Strict production gaps:

- The final account-restore login can trigger Taobao/Eleme risk verification such as SMS code or "current environment abnormal" checks. The script stops after one attempt and does not repeatedly automate login.
- The task is not yet a fully unattended production job until account restore is handled by a stable trusted profile, manual pre-login procedure, official authorization path, or platform-level operating rule.
- The monthly production window for opening the previous month has not yet been validated on the first real production date for this task.
- Platform integration is intentionally not done in this script repository; registry remains disabled until the platform owner wires scheduling, worker resource locks, and run monitoring.

## Production Readiness

Can go production now: **no, not as a strict unattended production task yet**.

The invoice business flow itself is validated, but production enablement is blocked by account-restore risk verification and pending platform integration.

Production config to replace or confirm:

| Config | Purpose | Production note |
| --- | --- | --- |
| Chrome/CDP profile | Holds Taobao/Eleme merchant login state. | Use a trusted Worker profile; avoid a fresh browser profile. |
| `TAOBAO_ELEME_INVOICE_EMAIL_DEFAULT` | Default invoice recipient. | Replace test email with the approved production finance recipient. |
| `TAOBAO_ELEME_INVOICE_EMAIL_BAOJI` | Baoji invoice recipient. | Replace test email with the approved production Baoji recipient. |
| `TAOBAO_ELEME_INVOICE_TOTAL_USERNAME` / password | Total account used to submit invoices. | Store only in ignored Worker env/config. |
| `TAOBAO_ELEME_INVOICE_RESTORE_USERNAME` / password | Personal work account restored after all projects finish. | Store only in ignored Worker env/config; decide how SMS/risk verification is handled. |
| `TAOBAO_ELEME_INVOICE_TOTAL_ACCOUNT_HINT` | Readiness check for the total account. | Set to a non-secret display hint that proves the browser is already on the total account. |
| Registry `enabled` | Platform scheduling. | Keep `false` until account strategy and first production watched run are accepted. |

Before enabling production:

- Confirm the account strategy: trusted long-lived profile, manual pre-login and restore, dedicated Worker/profile, or official authorization path.
- Confirm production recipient emails and Baoji routing with finance.
- Run the first real production window watched by a human, for example the 15th opening the previous month.
- Confirm all three invoice projects finish before account restore.
- Confirm the run policy when account restore fails: manual intervention, alerting, and whether the business run is considered complete.
- Keep env files, cookies, Chrome profile, invoices, run logs, source materials, and videos out of GitHub.

## Directory Contract

```text
taobao_eleme_invoice/
  README.md
  source_materials/
    README.md
    xbot_package/
      README.md
    video/
      README.md
```

Task code:

```text
taobao_eleme_invoice/
  runner.py
```

Command entrypoint:

```text
packages/finance-processing/scripts/run_taobao_eleme_invoice.py
```

Tests:

```text
packages/finance-processing/tests/taobao_eleme_invoice/
```

## Local Configuration

The task reads all sensitive values from local environment variables. Do not commit real values.

```powershell
$env:TAOBAO_ELEME_INVOICE_EMAIL_DEFAULT = "<default-test-email>"
$env:TAOBAO_ELEME_INVOICE_EMAIL_BAOJI = "<baoji-test-email>"
$env:TAOBAO_ELEME_INVOICE_TOTAL_USERNAME = "<total-account>"
$env:TAOBAO_ELEME_INVOICE_TOTAL_PASSWORD = "<total-account-password>"
$env:TAOBAO_ELEME_INVOICE_RESTORE_USERNAME = "<personal-account>"
$env:TAOBAO_ELEME_INVOICE_RESTORE_PASSWORD = "<personal-account-password>"
```

The command also reads the ignored local file `runtime/local/taobao_eleme_invoice.env` when it exists. Existing process environment variables take precedence over file values.

## Run

```powershell
conda activate qnh-playwright
python .\scripts\run_taobao_eleme_invoice.py --cdp-endpoint http://127.0.0.1:9224
```

Production is scheduled for the 15th of each month and opens the previous month's invoices. Production runs should include `--auto-login` so the task switches to the total account first and restores the personal account only after all three invoice projects finish:

```powershell
python .\scripts\run_taobao_eleme_invoice.py --cdp-endpoint http://127.0.0.1:9224 --auto-login
```

For controlled testing of the previous-month rule:

```powershell
python .\scripts\run_taobao_eleme_invoice.py --run-date 2026-06-15
```

For real browser validation against a specific historical month only:

```powershell
python .\scripts\run_taobao_eleme_invoice.py --target-year 2025 --target-month 12
```

## Migration Rules

- Start from the Yingdao/XBot package, especially `.dev/*.flow.json` and referenced Python.
- Treat video as visual confirmation, not the primary source of truth.
- Do not reuse sensitive group ids, tokens, account values, or local paths from the source package.
- Do not copy the weekly billing click flow unless the invoice flow proves it is the same business operation.
- Keep task-specific page actions inside this task directory.
- Promote shared helpers to `finance_automation/common/` only after another finance task truly reuses them.

## Required Handoff

Before this task can be enabled in the platform, provide:

- local run command;
- tests and results;
- real browser validation result;
- output or delivery validation;
- migration document under `docs/tasks/finance/invoice/`;
- updated pitfall ledger when new reusable problems are discovered;
- task-specific migration skill under `skills/xbot-playwright-migration/task-skills/`;
- non-secret platform registry and resource lock proposal.
