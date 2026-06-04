# Finance Processing

Finance Processing is the finance business domain package. It can contain multiple independent finance tasks, not only the first weekly billing task.

Current tasks:

| Task | Registry id | Folder | Status |
| --- | --- | --- | --- |
| Weekly billing export | `finance-weekly-export` | `weekly-billing` | Runnable |
| Taobao/Eleme invoice | `finance-taobao-eleme-invoice` | `invoice` | Planned migration |
| Delivery fee export | `finance-delivery-fee-export` | `settlement` | Runnable after local DB and DingTalk config |
| Cost price export | `finance-cost-price-export` | `settlement` | Runnable after local DB and DingTalk config |
| QNH profit loss by-channel ingest | `finance-profit-loss-by-channel-ingest` | `settlement` | Runnable after local test DB and QNH cookie config |
| QNH profit loss all-channel ingest | `finance-profit-loss-all-channel-ingest` | `settlement` | Runnable after local test DB and QNH cookie config |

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

## Delivery Fee Export

`finance-delivery-fee-export` is a pure Python task migrated from the XBot “配送费导出” package. It does not use Playwright or Chrome/CDP. The task queries MySQL, writes the Meituan delivery fee workbook, and can optionally deliver the generated file through the configured DingTalk route.

Required local-only database keys:

```powershell
$env:SPANAI_DELIVERY_FEE_DB_HOST = "<db-host>"
$env:SPANAI_DELIVERY_FEE_DB_USER = "<db-user>"
$env:SPANAI_DELIVERY_FEE_DB_PASSWORD = "<db-password>"
$env:SPANAI_DELIVERY_FEE_DB_NAME = "<db-name>"
```

Run local export only:

```powershell
python .\scripts\run_delivery_fee_export.py
```

Run export and delivery:

```powershell
python .\scripts\run_delivery_fee_export.py --deliver
```

## Cost Price Export

`finance-cost-price-export` is a pure Python task migrated from the XBot “成本价导出” package. It does not use Playwright or Chrome/CDP. The task queries MySQL, writes the Meituan cost price workbook, and can optionally deliver the generated file through the configured DingTalk enterprise robot route.

Required local-only database keys:

```powershell
$env:SPANAI_COST_PRICE_DB_HOST = "<db-host>"
$env:SPANAI_COST_PRICE_DB_USER = "<db-user>"
$env:SPANAI_COST_PRICE_DB_PASSWORD = "<db-password>"
$env:SPANAI_COST_PRICE_DB_NAME = "<db-name>"
```

Run local export only:

```powershell
python .\scripts\run_cost_price_export.py
```

Run export and delivery:

```powershell
python .\scripts\run_cost_price_export.py --deliver
```

## QNH Profit Loss Ingest

The two QNH profit loss ingest tasks are pure script migrations from XBot packages. They read the latest QNH `_et` cookie from the configured cookie database, call QNH APIs, and write data into MySQL with a transaction-protected idempotent replace strategy.

Local test database setup:

```powershell
python .\scripts\create_profit_loss_test_database.py --user <mysql-user> --password <mysql-password> --database spanai_qnh_test
```

Run by-channel ingest for the standard rolling 33-day window:

```powershell
python .\scripts\run_profit_loss_by_channel_ingest.py
```

Run all-channel ingest for the standard rolling 33-day window:

```powershell
python .\scripts\run_profit_loss_all_channel_ingest.py
```

Use `--target-date YYYY-MM-DD` only for a single-date repair or local smoke test. Normal scheduled runs must not pass `--target-date`.

真实 cookie 数据库、mtgsig 服务地址、数据库账号只放在任务级 `config.local.json` 或环境变量中，不提交 GitHub。
