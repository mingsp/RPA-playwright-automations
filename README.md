# SpanAI Playwright Automations

Private Playwright automation scripts for SpanAI business workflows.

## Layout

- `packages/finance-processing`: finance domain package; contains multiple finance tasks such as weekly billing and invoice automation.
- `packages/realtime-processing`: realtime domain package for realtime business data jobs.
- `packages/t1-processing`: T-1 domain package for previous-business-day jobs.
- `registry`: YAML job definitions consumed by `automation-platform`, grouped as `registry/<domain>/<folder>/<task-id>.yaml`.
- `skills/xbot-playwright-migration`: reusable Skill for migrating Yingdao/XBot RPA workflows into Playwright.
- `skills/README.md`: Skill package location and install concept for migration developers.
- `docs/repository-architecture.md`: long-term repository directory, task, registry, and docs structure.
- `docs/development-preparation.md`: pre-development checklist for GitHub access, Python, Chrome login state, local config, XBot source materials, and Skill setup.
- `docs/coworker-development-mechanism.md`: complete coworker workflow for migrating one Yingdao business task with Codex and handing it to the platform owner.
- `docs/migration-skill-package-collection.md`: which migration Skill or supporting Skill to use at each development stage.
- `docs/migration-deliverable-standard.md`: final handoff standard for a completed local migration project.
- `docs/setup-finance.md`: detailed finance script installation, Chrome CDP, manual run, and troubleshooting guide.
- `docs/finance-taobao-yingdao-flow.md`: Yingdao source-of-truth mapping for the Taobao Flash finance export flow.
- `docs/finance-weekly-export-closure.md`: finance migration closure notes, real-run acceptance evidence, and reusable pitfalls.
- `docs/rpa-migration-pitfalls-and-solutions.md`: long-term pitfall and solution ledger for all RPA-to-Playwright migrations.
- `docs/xbot-migration-skill-quality-review.md`: review of whether the migration Skill is reusable for finance, realtime, T-1, and other Yingdao migrations.

The migration Skill is intentionally layered. Before starting a new task, use its preflight, flow-analysis, pitfall-ledger, implementation, platform-worker, and validation references so known finance-migration failures are handled before development starts.

Registry files can also declare resource locks. The platform uses these locks to run unrelated jobs in parallel while keeping shared browser profiles, platform accounts, and output directories exclusive.

Before adding a new migration task, read `docs/repository-architecture.md` and create the task under the correct business domain and folder.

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
