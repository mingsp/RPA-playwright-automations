# Taobao/Eleme Finance Invoice Task

Business task id: `finance-taobao-eleme-invoice`

This task is reserved for the Taobao/Eleme finance invoice migration. It belongs to the finance domain and the `invoice` folder.

## Business Purpose

This automation migrates the existing Yingdao/XBot finance invoice workflow into Playwright. It submits monthly Taobao/Eleme invoice applications for the previous calendar month, using the total account for invoice submission and switching back to the personal work account at the end.

## Current Status

- Status: script implemented, pending real browser validation
- Registry: `registry/finance/invoice/finance-taobao-eleme-invoice.yaml`
- Default registry state: disabled until the real workflow is implemented and verified
- Source material folder: `source_materials/`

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
- non-secret platform registry and resource lock proposal.
