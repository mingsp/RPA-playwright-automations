# Finance Automation Setup

This document explains how to run `finance-weekly-export` without the platform. Most teammates should use the platform guide in `RPA-automation-platform/docs/setup-and-operations.md`; this page is for script debugging and finance-flow verification.

## 1. Prerequisites

- Windows 10 or Windows 11.
- Anaconda or Miniconda.
- Google Chrome.
- Access to Taobao Flash, JD Seconds, and Douyin Laike merchant backends.
- The `qnh-playwright` conda environment.

Activate the environment:

```powershell
conda activate qnh-playwright
```

Install package dependencies:

```powershell
$env:SPANAI_HOME = "<spanai-automation-workspace>"
Set-Location (Join-Path $env:SPANAI_HOME "playwright-automations\packages\finance-processing")
python -m pip install -r requirements.txt
```

## 2. Configure Output

Choose a local output directory:

```powershell
$env:SPANAI_FINANCE_OUTPUT_DIR = Join-Path $env:SPANAI_HOME "finance-outputs"
$env:SPANAI_CDP_ENDPOINT = "http://127.0.0.1:9224"
$env:SPANAI_DOUYIN_GROUP_ID = "<douyin-laike-group-id>"
```

Final files are written under:

```text
%SPANAI_FINANCE_OUTPUT_DIR%\exports\<week-start>_<week-end>
```

## 3. Browser Login Environment

By default, the finance runner automatically starts a dedicated logged-in Chrome profile when the browser automation endpoint is not available.

For script debugging, you can still start a reusable Chrome automation profile manually:

```powershell
Set-Location (Join-Path $env:SPANAI_HOME "playwright-automations\packages\finance-processing")
.\scripts\launch_chrome_cdp.ps1
```

If the profile is new, log in once to all three merchant systems in the opened Chrome window. The login state remains in that local profile until the profile is deleted or the merchant platform expires the session.

If another Chrome window is already using the same automation profile and the automation endpoint cannot be opened, close that Chrome window and run the task again.

## 4. Run All Platforms

```powershell
Set-Location (Join-Path $env:SPANAI_HOME "playwright-automations\packages\finance-processing")
conda activate qnh-playwright
python .\scripts\run_weekly_finance_exports.py --platform all --cdp-endpoint http://127.0.0.1:9224
```

The default date window is always the previous complete Monday-to-Sunday week. If today is Wednesday 2026-05-27, the exported window is still 2026-05-18 to 2026-05-24.

## 5. Run A Specific Week Or Platform

Specific week:

```powershell
python .\scripts\run_weekly_finance_exports.py --week-start 2026-05-18 --platform all
```

Single platform:

```powershell
python .\scripts\run_weekly_finance_exports.py --platform taobao
python .\scripts\run_weekly_finance_exports.py --platform jd
python .\scripts\run_weekly_finance_exports.py --platform douyin
```

`--week-start` must be a Monday.

## 6. Expected Output

For a successful weekly run, the script produces:

- one Taobao workbook with only the required five sheets retained;
- one JD workbook extracted from the downloaded zip;
- one Douyin workbook;
- one `manifest.json` with platform status and validation details.

The runner submits all platform exports first and then polls downloads in the background, so one slow platform does not block the initial export submission for the others.

## 7. Tests

```powershell
Set-Location (Join-Path $env:SPANAI_HOME "playwright-automations\packages\finance-processing")
conda activate qnh-playwright
python -m pytest -q
```

## 8. Troubleshooting

- Browser connection fails: close normal Chrome windows that use the same profile, then rerun the task or start Chrome through `scripts\launch_chrome_cdp.ps1`.
- Merchant page asks for login: log in again in the Chrome CDP window.
- Taobao date looks wrong: verify the bill-date validation in `manifest.json`; non-bill fields such as payment date may be later than the bill week.
- Douyin pending-record limit appears: the script clears old export records before submitting a new export; rerun after cleanup.
- JD downloads a zip: this is expected; the script extracts the single workbook and validates the billing period.
