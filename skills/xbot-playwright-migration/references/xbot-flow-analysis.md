# XBot Flow Analysis

Use the XBot package as the gold standard for existing business migrations.

## Read Order

1. List `.dev/*.flow.json`.
2. Identify the main flow, subflows, and entry node.
3. Inspect node order, labels, conditions, retries, loops, variables, and error branches.
4. Open referenced Python scripts and custom code.
5. Search for browser selectors, URLs, API listeners, file paths, chat targets, output handling, and manual wait logic.
6. Compare against videos only after the flow is understood.
7. Compare the mapped flow against any existing Playwright code and record intentional differences.

If a flow package exists, do not start from a video or from manual guessing. The flow is the gold standard; videos are for confirming visual timing and missing UI context.

## What To Extract

- Page URLs and route transitions.
- Click/type/select targets with visible labels and fallback selectors.
- Waits: explicit wait nodes, status polling, sleeps, modal checks.
- Business variables: date ranges, store names, task IDs, file names, response fields.
- Branches: popup handling, empty data, generation failure, login/captcha.
- External actions: DingTalk send, local file copy, Python transforms, API requests.

## Python Classification

Every referenced Python file must be classified before coding:

| Role | What To Extract |
| --- | --- |
| Business data fetch | Store ids, account ids, date rules, report types, filters. |
| API listener/parser | URL patterns, response fields, schema, aggregation rules. |
| DOM/table helper | Row matching keys, status text, retry rules. |
| File processor | Sheet selection, columns, zip extraction, filename rules. |
| Delivery helper | Message type, file upload method, target variable name. |
| Local utility | Temporary paths, sleeps, logging, non-business helpers. |

Do not dismiss Python as "only helper code" until this classification is done.

## Sensitive Data Rule

Flow files may include real production targets. Treat these values as toxic:

- DingTalk group IDs, chat IDs, open conversation IDs, webhook tokens.
- App keys, secrets, robot codes, access tokens.
- Local machine paths and user names.
- Account names, passwords, cookies, downloaded files.

Use them only to infer that a delivery step exists. Replace with current user-provided config or environment variables.

## Flow Mapping Output

Produce a neutral map:

```text
Step | XBot node | Business action | Playwright action | Wait condition | Validation
```

Do not start coding until this map explains the happy path and the known exception paths.

Recommended expanded map:

```text
Step:
Source node:
Business state before:
Action:
Business state after:
Wait condition:
Validation:
Exception/popup path:
Must-not-repeat rule:
```

## Gold Standard SOP Output

For existing XBot tasks, the neutral map must be expanded into a node-level SOP before implementation or live-page exploration. This is the main guard against turning a simple inherited click flow into guesswork.

Use this table shape:

```text
Order | Flow file | XBot node id/name | Node type | Page/modal/frame state | Exact action | Click target | Input/select value | Wait time or wait condition | Success proof | Exception/popup handling | Referenced Python | Playwright mapping | Allowed deviation
```

Every row must be traceable to `.flow.json`, referenced Python, or a video note marked as visual confirmation only.

Required precision:

- `Exact action` names the real operation: click, type, select, wait, loop, branch, API listener, file operation, account switch, or delivery.
- `Click target` names the visible button/menu/tab/link when known, not only "click next".
- `Input/select value` records the business value or variable source, with secrets redacted.
- `Wait time or wait condition` records fixed sleeps, explicit wait nodes, polling loops, retry counts, timeout values, and state-based waits.
- `Success proof` records the visible state, variable, response field, table row, file, delivery result, or page transition that proves the step worked.
- `Exception/popup handling` records modal names, dismiss buttons, empty-state branches, login/captcha stops, retry branches, and cleanup.
- `Referenced Python` records called file/function plus input/output/business purpose.
- `Playwright mapping` records locator/frame strategy, response listener, request guard, idempotency rule, file validation, or diagnostic guard.
- `Allowed deviation` is `No` unless the business owner or flow evidence justifies a difference.

Do not write Playwright business code until this SOP is complete enough that another developer could manually follow it.

## Precision Checks

Before implementing, answer these from the flow:

- What is clicked or typed first, second, and third?
- Which step waits for data to appear before the next click?
- Which popup or modal can appear, and how does the flow dismiss it?
- Which export/download step is submit-only, and which step polls or refreshes?
- Which Python snippets are business transforms versus helper plumbing?
- Which variables are true business inputs, and which are local runtime details?

If the Playwright script behavior differs from the flow, explain why before changing the sequence.

## Anti-Guessing Rule

If real browser behavior keeps failing:

1. Stop retries.
2. Reopen the Gold Standard SOP.
3. Find the first step where live state differs from mapped state.
4. Capture focused diagnostics: screenshot when safe, current URL, frame URLs, visible text, relevant response shape, and blocking modal state.
5. Add diagnostics or a guard for that exact mismatch.
6. Rerun from the smallest reproducible step.

Repeated refreshes, repeated export clicks, or repeated locator changes without flow comparison are failures of analysis, not debugging progress.

Live-page diagnostics can explain why a step is blocked; they must not replace the XBot flow as the source of business truth.
