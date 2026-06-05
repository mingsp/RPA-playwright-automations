# Finance Processing

Finance Processing is the finance business domain package. It contains multiple independent finance automation and pure-script tasks, not only the first weekly billing task.

Current tasks:

| Task | Registry id | Folder | Status |
| --- | --- | --- | --- |
| Weekly billing export | `finance-weekly-export` | `weekly-billing` | Runnable; production-ready after Worker production config is present |
| Taobao/Eleme invoice | `finance-taobao-eleme-invoice` | `invoice` | Business flow validated; strict unattended-production gaps documented |
| Delivery fee export | `finance-delivery-fee-export` | `settlement` | Runnable after local DB and DingTalk config |
| Cost price export | `finance-cost-price-export` | `settlement` | Runnable after local DB and DingTalk config |
| QNH profit loss by-channel ingest | `finance-profit-loss-by-channel-ingest` | `settlement` | Runnable after local test DB and QNH cookie config |
| QNH profit loss all-channel ingest | `finance-profit-loss-all-channel-ingest` | `settlement` | Runnable after local test DB and QNH cookie config |

## Weekly Billing Export

The weekly finance export automation collects billing files for:

- Taobao Flash (`淘宝闪购`)
- JD Seconds (`京东秒送`)
- Douyin Laike (`抖音来客`)

For a run date of 2026-05-25, the exported business window is 2026-05-18 to 2026-05-24. The same previous Monday-Sunday range is used no matter which weekday the script runs on.

```powershell
conda activate qnh-playwright
python .\scripts\run_weekly_finance_exports.py --platform all --cdp-endpoint http://127.0.0.1:9224
```

The runner first checks the configured browser endpoint. If it is not available, it starts the dedicated automation Chrome profile automatically. Final files are written under `exports\<week-start>_<week-end>` inside the output directory.

The finance runner uses a two-phase export model:

1. Submit all requested platform export tasks.
2. Poll pending tasks until each task has produced, downloaded, and validated its final file.

## Taobao/Eleme Invoice

The invoice task submits monthly invoice applications in the Taobao/Eleme invoice service. It follows the Yingdao flow: switch to the total account, submit the previous calendar month's invoices for technical service fee, store promotion fee, and call/order value-added service, then switch back to the personal work account.

Local-only environment values can be provided through ignored Worker env or:

```text
runtime/local/taobao_eleme_invoice.env
```

Run:

```powershell
conda activate qnh-playwright
python .\scripts\run_taobao_eleme_invoice.py --cdp-endpoint http://127.0.0.1:9224
```

Production should run on the 15th of each month at 12:30 and open the previous month's invoices. In production, use `--auto-login` only after the trusted account strategy is accepted:

```powershell
python .\scripts\run_taobao_eleme_invoice.py --cdp-endpoint http://127.0.0.1:9224 --auto-login
```

Use `--run-date YYYY-MM-DD` only for controlled testing of the previous-month calculation. Use `--target-year YYYY --target-month M` only for real browser validation against a specific historical invoice month. The task writes a non-secret manifest under `outputs\invoice\<yyyy-mm>\manifest.json`.

## Delivery Fee Export

`finance-delivery-fee-export` is a pure Python task migrated from the XBot “配送费导出” package. It does not use Playwright or Chrome/CDP. The task queries MySQL, writes the Meituan delivery fee workbook, and can optionally deliver the generated file through the configured DingTalk route.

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

Run by-channel ingest for the standard rolling 33-day window ending at T-2:

```powershell
python .\scripts\run_profit_loss_by_channel_ingest.py
```

Run all-channel ingest for the standard rolling 33-day window ending at T-2:

```powershell
python .\scripts\run_profit_loss_all_channel_ingest.py
```

Use `--target-date YYYY-MM-DD` only for a single-date repair or local smoke test. Normal scheduled runs must not pass `--target-date`. The two profit loss ingest tasks are currently manual-only until platform-side run-log visibility is improved.

真实 cookie 数据库、mtgsig 服务地址、数据库账号、钉钉配置、账号密码和本机路径只放在任务级 `config.local.json`、`runtime/local/` 或 Worker 环境变量中，不提交 GitHub。
