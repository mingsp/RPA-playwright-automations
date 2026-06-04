---
name: xbot-playwright-migration
description: Use when migrating Yingdao/XBot/RPA packages, .flow.json files, recorded RPA videos, or business collection jobs into SpanAI Playwright automations and platform-managed tasks. Applies to finance, realtime, T-1, Meituan, order, store, report, API-listening, file-export, page-operation, DingTalk/file delivery, worker execution, and two-layer platform workflows.
---

# XBot Playwright Migration

## Core Principle

Existing Yingdao/XBot tasks must be migrated from the gold-standard flow, not from page guessing. Build a business-specific Playwright automation, isolate all secrets, prove it with real local output, and prepare a clean handoff package. Do not modify the automation platform unless the user explicitly asks for platform-owner work.

If a complete XBot package exists, read `.dev/*.flow.json` and referenced Python before browser experiments. Video is visual confirmation, not the primary source of truth.

The gold-standard flow must be translated into an executable SOP before implementation. A loose summary is not enough: the SOP must name the source node, exact click/type/select action, wait, validation, exception path, and Playwright mapping for each business step.

## Load The Right Layer

Read only the files needed for the current task:

| Need | Read |
| --- | --- |
| Start a new migration | `references/migration-preflight.md` |
| Understand business scope | `references/business-discovery.md` |
| Parse XBot package | `references/xbot-flow-analysis.md` |
| Choose automation pattern | `references/migration-patterns.md` |
| Handle async exports | `references/async-export-idempotency.md` |
| Implement robust Playwright | `references/implementation-playbook.md` |
| Avoid repeated failures | `references/pitfall-ledger.md` |
| Prepare platform handoff | `references/platform-integration.md` |
| Server/Worker/DingTalk acceptance | `references/platform-delivery-acceptance.md` |
| Worker operations | `references/platform-worker-operations.md` |
| Validate before done | `references/validation-checklist.md` |
| Reuse prompts | `references/prompt-templates.md` |
| Finance example only | `references/finance-case-study.md` and `references/finance-closure-lessons.md` |
| Similar completed task exists | `skills/task-skills/<task-id>/SKILL.md` |

## Gold Standard SOP Gate

When a complete XBot package is available, this gate is mandatory before Playwright business code, live-page trial, selector guessing, or repeated browser retries.

The migration agent must produce a source-node traceable SOP with:

- flow file, node id/name/type, and referenced Python for each step;
- current page, modal, iframe, or browser state;
- exact action: button clicked, field typed, option selected, file handled, API/listener triggered;
- exact wait: fixed sleep from XBot, element/state wait, polling loop, retry count, timeout, or manual wait;
- success proof: visible state, variable value, response field, table row, file, or delivery signal;
- exception path: popup, empty state, login/captcha, slow load, failure branch, cleanup, retry, or stop condition;
- Playwright mapping: locator/frame strategy, request/listener strategy, idempotency guard, validation, and diagnostics.

Until this SOP exists and explains the happy path plus known exception paths:

- do not write or expand Playwright business code;
- do not open the live page to discover the workflow;
- do not repeatedly refresh, change selectors, or click through the page by guesswork;
- do not change the XBot operation order unless the difference is documented and approved.

If the live page later disagrees with the SOP, stop at the first mismatch. Capture focused diagnostics such as screenshot, URL, frame list, visible text, or response payload shape, then compare that state to the SOP before changing code.

## Mandatory Workflow

1. Run the preflight gate.
   - Confirm source artifacts, business output, schedule/window rule, login environment, delivery target, and acceptance evidence.
   - If a full XBot package exists, locate `.dev/*.flow.json` and referenced Python before opening the live page.

2. Produce the Gold Standard SOP before coding.
   - Map XBot nodes to business action, exact UI/API action, wait condition, validation, exception path, and Playwright mapping.
   - Treat embedded Python as business logic until proven otherwise; it may fetch stores, listen to APIs, filter rows, or prepare delivery.

3. Choose the smallest correct implementation pattern.
   - Export task: filters, query, submit export, poll/download, validate, deliver.
   - API-listening task: register listener, trigger action, capture response, extract fields, validate schema.
   - Page-operation task: check state, operate once, verify state transition.
   - Mixed task: split into subflows with explicit handoff data.

4. Implement guards for the fragile business facts.
   - Date/window, store/account scope, report type, duplicate submit, popup handling, download completion, delivery route, and worker environment.
   - Use condition-based waits and request/file validation. Do not rely on one visible label or repeated page refreshes.

5. Validate in layers.
   - Unit tests for date logic, selectors, request guards, file processing, idempotency, and platform view models.
   - Real browser run for the actual merchant/backend page.
   - A local command run that proves the migrated business task works on the developer machine.
   - Platform-triggered run only when the user explicitly asks this agent to do platform-owner integration.
   - Real delivery or database write when delivery is in scope.

6. Record reusable learning.
   - Update docs and this skill when a new pitfall is discovered and fixed.
   - Update or create the task-level skill under `skills/task-skills/<task-id>/SKILL.md` when a complete task is delivered.
   - Keep business summaries readable; keep secrets, local paths, and machine details out of GitHub.

## Gold-Standard Translation Rules

| XBot Evidence | Migration Action |
| --- | --- |
| `.flow.json` click sequence | Preserve operation order unless a deliberate change is documented and tested. |
| XBot wait or loop | Convert to condition-based Playwright polling; avoid blind sleeps except short UI settling waits. |
| XBot embedded Python | Read it as business logic; it often extracts store IDs, listens to APIs, or picks table rows. |
| Download center loop | Model submit and collect separately; refresh the records view, not the main form. |
| Target group or robot in flow | Treat as sensitive historical config; never reuse unless the user provides it for this run. |
| Table column logic | Match the same business row by date/scope/type/status, not by row position alone. |

## Decision Rules

- Do not force every task into the finance/Taobao pattern. Use the current business and flow package.
- For scheduled fresh exports, submit once, then poll the submitted remote job.
- For resume/retry flows, adopt a same-scope running or ready export only when the business rule permits reuse.
- For API-listening flows, prefer response capture over DOM scraping when the XBot Python proves data comes from an API.
- For visible-browser workflows, keep Playwright execution on a trusted Windows Worker when login state and visual debugging matter.
- For delivery, use only the current run's configured target. Never use group ids or robot settings found inside XBot packages.

## Non-Negotiables

- Do not skip `.flow.json` analysis for existing XBot tasks.
- Do not treat a high-level flow summary as enough; produce the node-level Gold Standard SOP first.
- Do not start with video frame-by-frame analysis when a full XBot package is available.
- Do not browser-guess through repeated retries before mapping the gold-standard flow.
- Do not continue implementation when live behavior differs from the SOP; diagnose the first mismatch before changing code.
- Do not commit local disk paths, account names, tokens, chat IDs, webhooks, screenshots with identifiers, or flow secrets.
- Do not use DingTalk targets found inside flow packages.
- Do not create duplicate export jobs within one run after submitting the same scope.
- Do not block independent platforms while waiting for one large async export when the workflow supports submit-then-collect.
- Do not mark a task complete because local files exist; platform runs and delivery may still be broken.
- Do not ask ordinary migration developers to change `automation-platform`; they should deliver a tested script package, handoff notes, and a registry proposal for the platform owner.
- Do not show selectors, CDP ports, local paths, or implementation constraints in business-facing UI.
- Do not say DingTalk delivery is complete until the real target receives at least one file or message.

## Red Flags

Stop and re-investigate when any appear:

- The browser refreshes repeatedly without a state-changing action.
- A script waits on one label, such as `账单时间`, while frame route or DOM readiness is uncertain.
- Date inputs look correct but exported request payload or downloaded file has another date range.
- Store/account scope is not explicitly confirmed after selection.
- Download center shows the right date but wrong report type or stale old row.
- The run generated files but platform status says delivery is unconfigured.
- DingTalk reports `invalid.openConversationId`, robot not found, or a copied group id mismatch.
- A long-running Worker/server still uses old env or old code after a fix.
- A previous failed run is used as proof that the current code works.

## Completion Checklist

- Business model and acceptance evidence written down.
- XBot `.flow.json` and referenced Python mapped into a node-level Gold Standard SOP.
- Sensitive values isolated outside Git.
- Playwright flow follows the mapped business workflow.
- Key filters and submit operations have guards.
- Async export/download logic separates submit from collect where useful.
- Files, rows, API fields, or messages are validated.
- A platform handoff proposal is prepared when the task will later be managed by the automation platform.
- A real UI/API platform run succeeds only when platform-owner integration is explicitly in scope.
- Real DingTalk/database/downstream delivery succeeds when requested.
- Tests pass.
- Task README, migration document, pitfall record, and task-level skill are updated.
- Secret/local-path scan is clean.
- GitHub commit uses the allowed account.
