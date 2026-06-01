# SpanAI Playwright Automations

Private Playwright automation scripts for SpanAI business workflows.

## Layout

- `packages/finance-processing`: active weekly finance export flow for Taobao Flash, JD Seconds, and Douyin Laike.
- `packages/realtime-processing`: reserved for realtime business data jobs.
- `packages/t1-processing`: reserved for T-1 business data jobs.
- `registry`: YAML job definitions consumed by `automation-platform`.
- `skills/xbot-playwright-migration`: reusable Skill for migrating Yingdao/XBot RPA workflows into Playwright.
- `docs/setup-finance.md`: detailed finance script installation, Chrome CDP, manual run, and troubleshooting guide.
- `docs/finance-taobao-yingdao-flow.md`: Yingdao source-of-truth mapping for the Taobao Flash finance export flow.
- `docs/finance-weekly-export-closure.md`: finance migration closure notes, real-run acceptance evidence, and reusable pitfalls.

The migration Skill is intentionally layered. Before starting a new task, use its preflight, flow-analysis, pitfall-ledger, implementation, platform-worker, and validation references so known finance-migration failures are handled before development starts.

Registry files can also declare resource locks. The platform uses these locks to run unrelated jobs in parallel while keeping shared browser profiles, platform accounts, and output directories exclusive.

## Current Priority

The first runnable workflow is `finance-weekly-export`. It exports the same previous Monday-to-Sunday date range from all three finance systems. When the platform is configured with DingTalk delivery, the platform pushes the final three files to the target group after a successful run.

Set machine-specific paths through environment variables rather than committing them:

```powershell
$env:SPANAI_FINANCE_OUTPUT_DIR = "<finance-output-directory>"
$env:SPANAI_PYTHON = "<path-to-qnh-playwright-python>"
```

Install finance script dependencies:

```powershell
Set-Location .\packages\finance-processing
python -m pip install -r requirements.txt
```

Run finance tests from the package directory:

```powershell
Set-Location .\packages\finance-processing
$env:SPANAI_PYTHON -m pytest -q
```
