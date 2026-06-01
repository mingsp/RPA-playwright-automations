# Implementation Playbook

Use this after the preflight and flow map are complete.

## 1. Branch And Scope

Create or confirm a task branch before modifying a working automation:

```text
feature/<domain>-<task>
fix/<domain>-<problem>
docs/<topic>
```

Keep one business migration or one stabilization effort per branch. Do not mix new business tasks with platform redesign unless the platform change is required for that task.

## 2. Package Shape

Prefer this layout for business automations:

```text
packages/<domain>-processing/
  scripts/
  <package_name>/
    runner.py
    dates.py
    downloads.py
    manifest.py
    platforms/
  tests/
```

For tasks that will later be platform-managed, ordinary migration developers should prepare a registry proposal:

```text
registry/<task-id>.yaml
```

The registry proposal owns business metadata, schedule, command, resources, and delivery route id. It must not contain secrets. Do not commit platform changes unless the user explicitly asks for platform-owner integration.

## 3. Browser Readiness

Avoid single-label waits for complex merchant pages.

Use a combined readiness condition:

- correct frame or page route;
- key labels present;
- required inputs present;
- action buttons enabled;
- no blocking modal;
- expected data table or empty state rendered.

When a frame cannot be found, include the current page URL and frame URLs in the error. This turns a timeout into a diagnosable state.

## 4. Selectors

Prefer selectors in this order:

1. Business-visible roles, labels, and button names.
2. Stable attributes used by the platform.
3. XBot selector evidence translated to Playwright.
4. Text fallback with surrounding scope.

Never rely only on row position when the business flow matches by date, report type, account, status, or store scope.

## 5. Filter Confirmation

Any business-critical filter needs write-and-read validation:

- Date range: set start/end, then read inputs or request payload.
- Store scope: select all or target stores, then read the selected label/list.
- Account/group: verify current account or group id from page state or request.
- Report type: verify the selected tab/export type.

For high-risk exports, add a request guard that validates the submitted payload before treating the export as accepted.

## 6. Async Export Pattern

Use submit/collect separation for remote exports:

```text
submit phase:
  open platform
  set filters
  search/query
  submit export exactly once
  return PendingExport

collect phase:
  open records/download center
  poll status with bounded timeout
  download when ready
  wait for stable file
  validate/process
```

This keeps slow workbooks from blocking independent platforms.

Rules:

- After submit, adopt and poll the submitted same-scope job.
- Refresh the records view, not the main form, unless the flow says otherwise.
- Do not resubmit during the same run because a file is still generating.
- Match records by business scope: date, report type, store/account, and status.
- Give large files a long timeout with clear failure text.

## 7. File Handling

Use deterministic output directories per run:

```text
<output-root>/<task>/<business-window>/<platform>/
```

For downloads:

- set the intended download directory immediately before the download click;
- wait until temporary suffixes disappear;
- wait for stable file size;
- validate workbook/zip content;
- write a manifest with source platform, file path, size, validation summary, and delivery status.

For zip files, extract into a run-specific directory and validate the expected file count before delivery.

## 8. API Listening Pattern

When XBot Python listens to web responses:

1. Register Playwright response listeners before the triggering action.
2. Filter by URL, method, status, and body shape.
3. Parse JSON with schema checks.
4. Extract only business fields.
5. Store fixtures without secrets for tests.

Do not replace a proven API-listening flow with DOM scraping unless the API is no longer available.

## 9. Delivery Pattern

Separate collection success from delivery success:

- Collection success means files/data were produced and validated.
- Delivery success means the real target received them.

If delivery fails after collection:

- keep the run failed in the current execution surface;
- preserve uploaded artifacts;
- retry delivery with existing artifacts instead of rerunning browser collection;
- fix configuration and restart long-running worker processes if they read env at startup.

## 10. Tests

Write focused tests for:

- date/window calculation;
- selector/frame readiness fallback;
- request guard parsing;
- duplicate submit prevention;
- download record matching;
- file validation and sheet/field filtering;
- registry proposal and delivery route metadata;
- worker claim/upload/finish flow when platform-owner integration is in scope.

Real browser runs are still required for merchant sites. Unit tests reduce regression risk but cannot prove login, popup, and download behavior alone.

## 11. Logging

Logs should help support without leaking secrets:

- record task id, platform, phase, business window, status, file count, and validation summary;
- redact tokens, chat ids, local profile paths, and account names;
- include page URL shape only when it does not reveal secrets;
- include frame URLs for debugging iframe failures.

## 12. Done Means

A migration is done only when:

- the mapped flow is implemented;
- unit tests pass;
- a real browser run succeeds;
- local real browser run succeeds and the platform handoff proposal is complete;
- platform run succeeds only when platform-owner integration is explicitly in scope;
- real delivery/database write succeeds when in scope;
- docs and skill lessons are updated;
- secret/local-path scan is clean.
