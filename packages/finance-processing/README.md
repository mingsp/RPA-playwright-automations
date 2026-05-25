# Finance Processing

Weekly finance export automation for:

- Taobao Flash (`淘宝闪购`)
- JD Seconds (`京东秒送`)
- Douyin Laike (`抖音来客`)

The first stage writes verified local files only. The default destination is:

`F:\work\SpanAI-work\WorkSpace\playwright\business-data-processing\finance-processing`

For a run date of 2026-05-25, the exported business window is 2026-05-18 to 2026-05-24. The same previous Monday-Sunday range is used no matter which weekday the script runs on.

## Run

Start or connect to a Google Chrome session that is already logged in to all three merchant backends and exposes a CDP endpoint, then run:

```powershell
conda activate qnh-playwright
python .\playwright\finance-processing\scripts\run_weekly_finance_exports.py --platform all --cdp-endpoint http://127.0.0.1:9224
```

To test a known week:

```powershell
python .\playwright\finance-processing\scripts\run_weekly_finance_exports.py --week-start 2026-05-18 --platform all
```

Final files are written under `exports\<week-start>_<week-end>` inside the output directory.

