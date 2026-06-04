# Pitfall Ledger

Use this before and during every migration. Each pitfall below happened or was exposed during the first finance migration and platform rollout. The important part is not the finance detail; it is the reusable prevention rule.

## 1. Source And Flow Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| Starting from video frame analysis even when a full XBot package exists. | Video shows visible actions but hides variables, loops, Python, response listeners, and delivery config. | Treat `.dev/*.flow.json` and referenced Python as the gold standard; use video only to confirm visual behavior. | Preflight must locate flow files before browser experiments. |
| Guessing page actions because the flow looks simple. | "Click date, click export" often hides waits, popups, table status, and row matching. | Build a source-node-to-Playwright flow map before coding. | Require a flow map with wait condition and validation for each action. |
| Producing only a high-level flow summary, then coding from page intuition. | The map says "click export" but omits exact node, button, wait, success proof, popup branch, or Python dependency. | Require a node-level Gold Standard SOP before coding or live-page exploration. | SOP rows must include source node, exact action, click target, wait, validation, exception path, referenced Python, and Playwright mapping. |
| Ignoring embedded Python in XBot. | XBot's visual nodes can call Python to fetch stores, listen to APIs, choose rows, or transform files. | Read every referenced Python script and classify its business role. | Do not call flow analysis complete until Python references are mapped. |
| Reusing XBot delivery group settings. | Flow packages may contain historical production group ids, robot codes, or local paths. | Use only current user-provided delivery config through ignored environment variables. | Treat all flow secrets as toxic evidence; never commit or run with them. |

## 2. Business Scope Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| Wrong weekly date range during manual testing. | Script logic or UI assumptions used current day/week instead of the previous complete business week. | Centralized previous Monday-to-Sunday calculation and tests. | Put date/window rule in preflight and unit tests before browser code. |
| Trusting visible date inputs only. | UI inputs can display one range while export request payload or selected row differs. | Added request-level date guard for export submission when possible. | Validate critical filters by reading both UI state and request/data evidence. |
| Store/account scope not selected. | The script proceeded after date selection without confirming "all stores" or target scope. | Added select-and-read guard for store scope before export. | Every critical filter needs write-and-read confirmation. |
| Treating a task-specific finance rule as a universal rule. | A previous migration pattern was reused without checking the current business flow. | Skill now requires task classification and pattern selection per migration. | Choose pattern from business + XBot flow, not from memory of the last task. |
| Smoke-test date windows leak into production-style runs. | A local config or command keeps `days=1` or `--target-date` from testing. | Standard tasks now reject accidental short windows unless a single-date repair is explicit. | Treat short windows as repair/smoke only; production-window tests must use the XBot business window. |

## 3. Taobao-Style Page Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| Timeout waiting for text such as `账单时间`. | The page was in a blank iframe, a different route, or React had not rendered the form yet. | Replaced single text wait with combined DOM readiness and frame diagnostics. | Wait for route/frame plus inputs/buttons/data state, not one label. |
| `about:blank` iframe errors. | Code tried to inspect or operate before the real business iframe loaded. | Added frame discovery with route/URL diagnostics and delayed readiness checks. | Include frame URLs in errors and use route-aware waiting. |
| Repeated page refresh with no real action. | Polling was aimed at the main form or wrong state, not the export records view. | After submitting export, open the download/records view and refresh that view only. | Poll the state that can actually change. |
| Opening old export records before scheduled fresh export. | Idempotency was applied too early for a task whose business rule is to submit a new weekly export. | Changed fresh scheduled flow to set filters, submit once, then poll the submitted record. | Decide fresh-submit versus precheck during preflight. |
| Downloading or matching the wrong Taobao report row. | Rows with similar dates but different report type or old failed attempts existed. | Match by date range, report type, status, and operation cell. | Never match export records by date alone. |
| Single-day or summary file instead of weekly all-bill file. | The clicked/exported item was not the required report type. | Enforced report/export type matching and post-download workbook validation. | Include report type in request guard and row matcher. |

## 4. Async Export And Download Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| One slow export blocks other platforms. | Script waited for download completion immediately after the first export. | Implemented submit-all-then-collect flow. | Independent platforms should submit first, then poll/download. |
| Duplicate export submission while a remote job is still generating. | Retry logic clicked export again instead of adopting the submitted same-scope job. | After submit, poll the submitted record and do not resubmit in the same run. | Keep an in-memory `PendingExport` state and business-scope matcher. |
| Fixed sleeps for large files. | Large workbooks can generate for several minutes; small sleeps either fail early or waste time. | Bounded polling with clear status, refresh interval, and long timeout. | Use condition-based polling and report timeout as a business failure. |
| Download clicked before setting the platform download directory. | Multiple platforms in one browser context can race and save files to the wrong directory. | Set download directory immediately before the actual download click. | Do not download during precheck; download only in collect phase. |
| Treating browser download event as file completeness. | File can exist while still being written or remain with a temp suffix. | Wait for temp suffix to disappear and size to stabilize. | File completion = stable final file plus readable validation. |
| ZIP output not extracted or validated. | Platform downloaded a compressed package but downstream expected an Excel file or specific content. | Extracted ZIP into run-specific folder and validated expected workbook count. | Add per-platform output type validation. |

## 5. Platform-Specific Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| JD succeeds locally but artifact handling is incomplete. | The downloaded file is compressed and needs extraction before manifest/delivery. | Added zip extraction and manifest artifact handling. | Record output type per platform. |
| Douyin run fails with missing group id env. | The URL requires a business group id that must not be committed. | Read group id from local environment and fail with a clear message if absent. | Preflight must list platform URL parameters and required local env. |
| Douyin export records remain above capacity after cleanup. | The platform has a remote export-record limit, and a fixed cleanup cap may leave enough old records to block or falsely stop a new export. | Delete dynamically based on current record count; allow a new export when records are below the hard platform limit; fail only when no capacity remains. | For every platform with export-record limits, model hard limit, safety target, cleanup loop, and manual fallback. |
| Merchant login state disappears in a new browser profile. | A new or server-side Chrome profile was launched instead of the trusted local profile. | Use the intended local Chrome automation profile and preserve it outside install/repo directories. | Separate server control plane from local Worker/browser executor. |
| Pure-script XBot tasks are rewritten as browser automations. | The flow package contains orchestration nodes, but the real business logic lives in Python. | Preserve the Python business logic, isolate secrets, and add runner/config/registry/tests instead of forcing Playwright. | When `.flow.json` only invokes Python modules, classify the task as pure script before writing browser code. |
| Long QNH API loops fail with `403 Forbidden`. | Smoke-test request delays are too short for a 33-day production-style window. | Restore XBot-style pacing and reject standard-window runs with date delay below 3 seconds. | Production-window tests must keep business pacing; only explicit smoke mode may shorten delays. |
| Playwright account restore triggers merchant login risk verification. | Automated login, account switching, stale cookies, or CDP-controlled browser signals can raise platform risk score. | Stop after one login attempt, record account restore failure, and require manual/trusted-profile handling instead of repeated retries. | Treat login state as a production precondition; do not make repeated automated login attempts part of the business flow. |

## 6. DingTalk Delivery Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| `invalid.openConversationId`. | The conversation id was not valid for the current app/robot path. | Stopped guessing and verified the delivery API path. | Test delivery with a small real file before full runs. |
| Robot not found. | Robot code or group binding did not match the application robot in the target group. | Used the verified `chatId` file-message path for current tests. | Prefer a verified channel over an unverified robot mode. |
| One wrong copied character in a group id. | Manual copy from screenshots can introduce subtle mismatch. | Rechecked the target identifier and restarted worker with corrected env. | Keep target ids in ignored config and avoid repeated manual retyping. |
| Generated files exist but run fails. | Delivery failed after collection. | Preserve artifacts, mark run failed, retry delivery after config fix. | Do not rerun browser collection to fix delivery-only failures. |
| UI says delivery is unconfigured after successful delivery config exists. | Server did not know local Worker-held delivery config. | Updated delivery status model to use configured environment/route signal. | Two-layer UI must distinguish server config and worker-local config. |

## 7. Two-Layer Platform Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| Server tries to run Playwright directly. | Control plane and executor roles were not separated. | Server set to control-only; Windows Worker claims and executes tasks. | Keep server for queue/history/artifacts; worker for visible browser/login. |
| Local-only success does not prove platform success. | Script bypassed queue, worker upload, run status, and delivery view model. | Required a platform-triggered run for acceptance. | Platform-managed tasks must be tested from UI/API. |
| Long-running server/worker still uses old code or env. | Process started before fixes or env changes. | Restarted the process after config/code changes. | After delivery/env/worker code changes, restart the relevant process. |
| Parallelism causes shared account/profile conflicts. | Multiple tasks can share Chrome profile, merchant account, or output path. | Registry resource locks declare exclusive resources. | New tasks must define resource locks before enabling parallel runs. |
| Page shows technical constraints to business users. | UI surfaced CDP/local-path details instead of business status. | Moved technical details to environment/settings/admin views. | Business pages show task, result, files, delivery, and readable errors only. |

## 8. Repository And Security Pitfalls

| Pitfall | Root Cause | Successful Fix | Prevention |
| --- | --- | --- | --- |
| Local disk paths or secrets appear in GitHub docs/issues. | Operational values were copied directly from the local run or XBot flow. | Use environment variables, ignored config, and generic route ids. | Run a secret/local-path scan before commit. |
| Generated files, SQLite data, logs, or downloads get staged. | Worktree contains real run outputs. | Keep outputs ignored and stage only source/docs/tests intentionally. | Always inspect `git status` and `git diff --stat` before commit. |
| Commit or issue uses the wrong account. | Multiple GitHub identities exist. | Check local Git identity and authenticated account before push/issue work. | Verify identity when user restricts account usage. |
| Fixes are not captured in reusable docs. | The team solves a pitfall once but future agents repeat it. | Update skill references and closure docs during migration closeout. | Make "docs/skill updated" part of the completion checklist. |
| A completed task lacks a task-level skill. | The implementation works locally, but future migrations cannot find the reusable task pattern. | Add `skills/task-skills/<task-id>/SKILL.md` and link it from task docs or skill collection docs. | Every completed task needs README, migration doc, pitfall update, and task-level skill before submit. |

## 9. Diagnostic Rule

When a run keeps failing:

1. Stop repeating browser attempts.
2. Compare current behavior to the XBot flow map.
3. Identify the exact state mismatch: route, frame, filter, row, status, file, delivery, worker, or config.
4. Add a focused guard/test around that mismatch.
5. Run the smallest validation first, then the full platform flow.

Repeated refresh or repeated export clicks are symptoms of missing state modeling, not progress.
