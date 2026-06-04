# Finance Processing

Finance Processing is the finance business domain package. It can contain multiple independent finance tasks, not only the first weekly billing task.

Current tasks:

| Task | Registry id | Folder | Status |
| --- | --- | --- | --- |
| Weekly billing export | `finance-weekly-export` | `weekly-billing` | Runnable |
| Taobao/Eleme invoice | `finance-taobao-eleme-invoice` | `invoice` | Business flow validated; strict production gaps documented |

The first runnable task is weekly finance export automation for:

- Taobao Flash (`淘宝闪购`)
- JD Seconds (`京东秒送`)
- Douyin Laike (`抖音来客`)

The first stage writes verified local files only. Set `SPANAI_FINANCE_OUTPUT_DIR` to choose the machine-local destination. If the variable is not set, the default destination is package-local `outputs`.

```powershell
$env:SPANAI_FINANCE_OUTPUT_DIR = "<finance-output-directory>"
$env:SPANAI_DOUYIN_GROUP_ID = "<douyin-laike-group-id>"
```

For a run date of 2026-05-25, the exported business window is 2026-05-18 to 2026-05-24. The same previous Monday-Sunday range is used no matter which weekday the script runs on.

## Run

The runner first checks the configured browser endpoint. If it is not available, it starts the dedicated automation Chrome profile automatically, then runs:

```powershell
conda activate qnh-playwright
python .\scripts\run_weekly_finance_exports.py --platform all --cdp-endpoint http://127.0.0.1:9224
```

If another Chrome window is already using the same automation profile and the automation endpoint cannot be opened, close that Chrome window and run the task again. The script keeps using the package-local automation profile unless `SPANAI_CHROME_USER_DATA_DIR` is set.

To test a known week:

```powershell
python .\scripts\run_weekly_finance_exports.py --week-start 2026-05-18 --platform all
```

Final files are written under `exports\<week-start>_<week-end>` inside the output directory.

## Execution Model

The finance runner uses a two-phase export model:

1. Submit all requested platform export tasks.
2. Poll pending tasks until each task has produced, downloaded, and validated its final file.

This prevents one slow platform download from blocking the initial export submission for the other platforms.

## Taobao/Eleme Invoice

The invoice task submits monthly invoice applications in the Taobao/Eleme invoice service. It follows the Yingdao flow: switch to the total account, submit the previous calendar month's invoices for technical service fee, store promotion fee, and call/order value-added service, then switch back to the personal work account.

Required local-only environment variables:

```powershell
$env:TAOBAO_ELEME_INVOICE_EMAIL_DEFAULT = "<default-test-email>"
$env:TAOBAO_ELEME_INVOICE_EMAIL_BAOJI = "<baoji-test-email>"
$env:TAOBAO_ELEME_INVOICE_TOTAL_USERNAME = "<total-account>"
$env:TAOBAO_ELEME_INVOICE_TOTAL_PASSWORD = "<total-account-password>"
$env:TAOBAO_ELEME_INVOICE_RESTORE_USERNAME = "<personal-account>"
$env:TAOBAO_ELEME_INVOICE_RESTORE_PASSWORD = "<personal-account-password>"
```

Alternatively, put the same `KEY=VALUE` pairs in the ignored local file:

```text
runtime/local/taobao_eleme_invoice.env
```

Run:

```powershell
conda activate qnh-playwright
python .\scripts\run_taobao_eleme_invoice.py --cdp-endpoint http://127.0.0.1:9224
```

Production should run on the 15th of each month and open the previous month's invoices. In production, use `--auto-login` so the task switches to the total account before the three invoice projects and restores the personal account after the full task finishes:

```powershell
python .\scripts\run_taobao_eleme_invoice.py --cdp-endpoint http://127.0.0.1:9224 --auto-login
```

Use `--run-date YYYY-MM-DD` only for controlled testing of the previous-month calculation. Use `--target-year YYYY --target-month M` only for real browser validation against a specific historical invoice month. The task writes a non-secret manifest under `outputs\invoice\<yyyy-mm>\manifest.json`.
