# Finance Closure Lessons

Use this reference when a future migration resembles the finance weekly export, or when a Playwright migration keeps failing after an apparently correct page flow.

This is not a universal template. It is a set of failure modes and fixes discovered while completing the first finance migration.

## 1. Flow Source Of Truth

The full XBot package was more valuable than operation video because it exposed:

- exact click order;
- selector intent;
- table column matching;
- refresh loops;
- embedded Python used to find rows and wait for download readiness;
- whether a step was a main-page action or a download-center action.

Rule: when a full XBot package is available, parse it first. Video can confirm the visual behavior, but it should not be the first or only source.

## 2. Taobao Finance Final Flow

Final accepted Taobao flow:

```text
open finance bill page
-> wait for bill form DOM
-> set previous Monday-Sunday bill date range
-> set store to 全部
-> search
-> click 导出全部账单
-> verify export request date payload
-> open 查看导出文件
-> find 全部账单导出 row for target date range
-> refresh records until generated
-> click download
-> keep required sheets
-> validate bill dates and row counts
```

Do not start scheduled weekly finance runs by checking historical export records. The business meaning is that this Playwright task submits the weekly export. Idempotent waiting starts after the script submits that export.

## 3. Timeout On `账单时间`

Symptom:

```text
Locator.wait_for: Timeout exceeded waiting for get_by_text("账单时间")
```

Root causes seen:

- iframe exists but its React app is still blank;
- iframe route has moved to download center;
- page route changed to the new bill page while code expects the old route;
- one text locator does not describe the full ready state.

Fix pattern:

- Wait for a combined business-ready condition:
  - bill form text present;
  - start/end date inputs present;
  - search action present;
  - export action present.
- Include frame URL/hash in failure messages.
- If the page is in the records route, navigate back only when the gold-standard flow requires form actions.

## 4. Date Safety

Visible date inputs are not enough.

For export tasks, add a request-level guard when possible:

- capture the export request after clicking export;
- parse the request payload;
- compare request start/end against the expected business period;
- abort or fail before a wrong export is created.

For weekly finance, the expected period is Monday 00:00:00 through Sunday 23:59:59 in China time.

## 5. Store Scope Safety

Taobao finance must export all stores.

Required guard:

```text
select store filter -> choose 全部 -> read current filter text -> continue only when text contains 全部
```

Never treat an empty dropdown value as all stores.

## 6. Async Export Pattern

Separate submit from collect.

Submit phase:

- open each platform;
- set filters;
- trigger export;
- return a `PendingExport`.

Collect phase:

- poll each pending task;
- refresh remote records view;
- download when ready;
- process and validate file.

This prevents one slow platform, such as a large Taobao workbook, from blocking JD and Douyin export submission.

## 7. Download Center Matching

Do not match only by date.

Taobao may show:

- `全部账单导出` for the real weekly finance file;
- `连锁汇总导出` for single-day summary rows;
- old rows from earlier failed experiments;
- disabled or non-anchor download text while a file is generating.

A correct matcher uses:

- task/report type when available;
- target date range;
- status/generation cell;
- final operation cell.

## 8. DingTalk Delivery

Real delivery must be tested with a real file.

Observed failure modes:

- `invalid.openConversationId`: the conversation id is not valid for the current app/robot.
- `robot 不存在`: the robot code is not the real code for an installed application robot.
- stale chat id: one character copied wrong can make the old chat API fail.

Current verified path:

```text
DingTalk media upload -> chatId file message
```

Use enterprise robot `sampleFile` only after the robot code and target group binding are verified. When both `chatId` and robot settings exist, prefer the verified `chatId` channel unless the task explicitly requires robot messages.

## 9. Platform Status

Two-layer architecture means the server may not hold secrets. A local Worker may own the actual delivery configuration.

UI state must not say "delivery unconfigured" when the execution environment has a valid delivery channel. At minimum:

- job registry declares non-secret delivery target id;
- local or server settings provide real delivery credentials;
- a real run has delivered files successfully.

If delivery fails after files are generated, keep the run failed; do not hide the failure. But after fixing delivery configuration, the platform's task-level delivery status should reflect the configured channel.

## 10. Evidence Required

Before calling a finance-like migration complete:

- platform run id or timestamp recorded;
- all expected files generated;
- file content validated;
- final files sent to the target group or destination;
- failures and fixes documented without secrets;
- tests pass in both script package and platform.
