# SpanAI Playwright Automations

Private Playwright automation scripts for SpanAI business workflows.

## Layout

- `packages/finance-processing`: active weekly finance export flow for Taobao Flash, JD Seconds, and Douyin Laike.
- `packages/realtime-processing`: reserved for realtime business data jobs.
- `packages/t1-processing`: reserved for T-1 business data jobs.
- `registry`: YAML job definitions consumed by `automation-platform`.

## Current Priority

The first runnable workflow is `finance-weekly-export`. It exports the same previous Monday-to-Sunday date range from all three finance systems, writes local files first, and leaves DingTalk push for a later phase.

Set machine-specific paths through environment variables rather than committing them:

```powershell
$env:SPANAI_FINANCE_OUTPUT_DIR = "<finance-output-directory>"
$env:SPANAI_PYTHON = "<path-to-qnh-playwright-python>"
```

Run finance tests from the package directory:

```powershell
Set-Location .\packages\finance-processing
$env:SPANAI_PYTHON -m pytest -q
```
