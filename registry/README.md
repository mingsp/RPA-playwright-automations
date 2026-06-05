# Registry Layout

Registry files are grouped by business domain and platform folder:

```text
registry/<domain>/<folder>/<task-id>.yaml
```

Examples:

```text
registry/finance/weekly-billing/finance-weekly-export.yaml
registry/finance/invoice/finance-taobao-eleme-invoice.yaml
registry/realtime/store-sales/realtime-store-sales.yaml
registry/t1/daily-report/t1-daily-report.yaml
registry/t1/profit-loss/finance-profit-loss-by-channel-ingest.yaml
```

The automation platform recursively loads `registry/**/*.yaml`. Keep real credentials and local machine paths out of registry files.
