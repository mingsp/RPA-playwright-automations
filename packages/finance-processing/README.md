# Finance Processing

Finance Processing is the finance business domain package. It can contain multiple independent finance tasks, not only the first weekly billing task.

Current tasks:

| Task | Registry id | Folder | Status |
| --- | --- | --- | --- |
| Weekly billing export | `finance-weekly-export` | `weekly-billing` | Runnable |
| Taobao/Eleme invoice | `finance-taobao-eleme-invoice` | `invoice` | Planned migration |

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
