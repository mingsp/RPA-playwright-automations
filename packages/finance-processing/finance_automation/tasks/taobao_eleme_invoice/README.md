# Taobao/Eleme Finance Invoice Task

Business task id: `finance-taobao-eleme-invoice`

This task is reserved for the Taobao/Eleme finance invoice migration. It belongs to the finance domain and the `invoice` folder.

## Business Purpose

This automation will migrate the existing Yingdao/XBot finance invoice workflow into Playwright. The task should eventually complete the invoice operation required by finance, produce the expected business evidence or files, and prepare a clean handoff for platform integration.

## Current Status

- Status: planned migration
- Registry: `registry/finance/invoice/finance-taobao-eleme-invoice.yaml`
- Default registry state: disabled until the real workflow is implemented and verified
- Source material folder: `source_materials/`

## Directory Contract

```text
taobao_eleme_invoice/
  README.md
  source_materials/
    README.md
    xbot_package/
      README.md
    video/
      README.md
```

When implementation starts, add task code here:

```text
taobao_eleme_invoice/
  runner.py
  platforms/
  processors/
```

Then expose a command entrypoint:

```text
packages/finance-processing/scripts/run_taobao_eleme_invoice.py
```

And add tests:

```text
packages/finance-processing/tests/taobao_eleme_invoice/
```

## Migration Rules

- Start from the Yingdao/XBot package, especially `.dev/*.flow.json` and referenced Python.
- Treat video as visual confirmation, not the primary source of truth.
- Do not reuse sensitive group ids, tokens, account values, or local paths from the source package.
- Do not copy the weekly billing click flow unless the invoice flow proves it is the same business operation.
- Keep task-specific page actions inside this task directory.
- Promote shared helpers to `finance_automation/common/` only after another finance task truly reuses them.

## Required Handoff

Before this task can be enabled in the platform, provide:

- local run command;
- tests and results;
- real browser validation result;
- output or delivery validation;
- migration document under `docs/tasks/finance/invoice/`;
- updated pitfall ledger when new reusable problems are discovered;
- non-secret platform registry and resource lock proposal.
