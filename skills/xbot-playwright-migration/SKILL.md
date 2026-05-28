---
name: xbot-playwright-migration
description: Use when migrating Yingdao/XBot/RPA automation packages, .flow.json files, recorded RPA videos, or existing business collection jobs into maintainable Playwright automations for SpanAI. Applies to finance, realtime, T-1, Meituan, order, store, report, API-listening, file-export, page-operation, and mixed workflows; includes flow-first analysis, sensitive-data isolation, implementation planning, real-run validation, DingTalk/file delivery checks, issue summaries, and reusable migration prompts.
---

# XBot Playwright Migration

## Core Rule

Treat the XBot/Yingdao flow package as the source of truth for an existing migration, but never reuse secrets from it. Build the Playwright script around the specific business workflow in front of you, not around a previous case.

## Workflow

1. Classify the business task before coding.
   - Export task: filters, query, export job, polling, download, file processing.
   - API-listening task: page action, network response capture, field extraction, aggregation.
   - Page-operation task: state check, form/button operation, submit guard, result validation.
   - Mixed task: split into the above subflows and define handoff data.

2. Read artifacts in this order.
   - Business docs and meeting/clarification notes.
   - XBot package files, especially `.dev/*.flow.json` and referenced Python.
   - Videos only after flow files, as visual confirmation or when flow is incomplete.
   - Existing Playwright/platform code and registry conventions.

3. Extract a neutral business model.
   - Entry URL and login/profile assumptions.
   - Inputs: date range, stores, accounts, platform, task type.
   - Actions: click/type/select/query/export/listen/download/transform/push.
   - Waiting conditions: modal disappears, table row appears, status changes, network response arrives, file stabilizes.
   - Outputs: files, rows, fields, messages, manifests.
   - Failure states and retry/timeout policy.
   - Platform placement: business category, folder, task name, schedule, resources, delivery target type.

4. Isolate sensitive information.
   - Do not copy group IDs, robot settings, tokens, local disk paths, account names, passwords, cookies, or personal machine details from flow files into code, docs, issues, commits, or logs.
   - Use only credentials and DingTalk targets explicitly provided for the current run.
   - Use environment variables or ignored local files for local-only configuration.

5. Choose the implementation pattern.
   - For export tasks, read `references/migration-patterns.md` and `references/async-export-idempotency.md`.
   - For flow parsing, read `references/xbot-flow-analysis.md`.
   - For platform registration and UI integration, read `references/platform-integration.md`.
   - For prompts and handoff text, read `references/prompt-templates.md`.
   - For the finance example only, read `references/finance-case-study.md`.

6. Implement with tests and real validation.
   - Write regression tests for fragile behavior before changing production code.
   - Run unit tests after code changes.
   - Run at least one real browser flow before calling the migration done.
   - Validate business outputs, not just process exit codes.
   - For platform-managed tasks, run from the platform UI/API at least once and verify the run record, artifacts, and configured delivery.

7. Record the migration.
   - Summarize completed business capability, real-run evidence, issues encountered, fixes, and next plan.
   - Keep issue summaries business-readable and free of local paths or secrets.
   - Push code only after tests, secret scan, and Git identity checks.

## Non-Negotiables

- Do not skip `.flow.json` analysis for existing XBot tasks.
- Do not blindly replay a previous finance/Taobao pattern on a new business.
- Do not use DingTalk targets found inside flow packages.
- Do not create duplicate export jobs when an existing same-scope job is already running or ready.
- Do not wait on downloads by blocking other independent submissions when the workflow supports async collection.
- Do not mark done without real output evidence.
- Do not leave a migrated task as a loose script when the project requires platform operation.
- Do not show implementation constraints, secrets, machine paths, or low-level selectors in business-facing platform UI.

## Completion Checklist

- Business-specific workflow modeled.
- Flow files read and mapped.
- Sensitive config isolated.
- Playwright actions match the business model.
- Idempotency guards added for submit/export operations.
- Files or captured data validated.
- DingTalk/file delivery tested when requested.
- Platform registry, business directory, schedule, resource locks, and delivery routing added when the task is platform-managed.
- Tests pass.
- Secret/local-path scan is clean.
- GitHub commit uses the allowed account.
