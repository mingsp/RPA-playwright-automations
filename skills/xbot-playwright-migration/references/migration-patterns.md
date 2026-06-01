# Migration Patterns

Pick the pattern based on the business workflow. Do not force all tasks into the finance export pattern.

## Export Task

Use for report downloads, statements, bills, settlement exports, and zip/excel outputs.

Choose the flow from the business rule and XBot package. There are two common variants.

Fresh scheduled export:

1. Open page.
2. Apply business filters.
3. Query/search.
4. Submit export once.
5. Open records/download center.
6. Poll records by status.
7. Download when ready.
8. Validate and transform file.
9. Deliver or record artifacts.

Resume or platform-with-existing-records:

1. Open records/download center.
2. Check existing export records for the same business scope.
3. Adopt a generating/ready same-scope task when business rules allow reuse.
4. Submit only when no valid same-scope task exists.
5. Poll, download, validate, deliver.

Implementation:

- Use `submit_*_export` to submit or adopt the remote job.
- Return `PendingExport`.
- Use `collect()` to poll/download/process.
- Keep independent platforms asynchronous where possible.
- Do not precheck existing records for a fresh scheduled task unless the XBot flow or business requirement says historical exports should be reused.
- Add request-level guards for high-risk filters such as date range, store scope, or report type when the site exposes an export API.

## API-Listening Task

Use when XBot listens to page network responses and extracts fields.

Flow:

1. Register response listener before the triggering action.
2. Trigger the page action.
3. Filter responses by URL/method/status/body shape.
4. Extract fields with schema checks.
5. Aggregate and validate rows.
6. Persist or deliver.

Implementation:

- Prefer Playwright response events over DOM scraping when the flow proves the data comes from APIs.
- Save example response shapes in tests or fixtures without secrets.

## Page-Operation Task

Use for tasks that submit forms, update records, acknowledge tasks, or click through operational workflows.

Flow:

1. Read current state.
2. Decide whether action is needed.
3. Apply minimal operation.
4. Wait for confirmed state change.
5. Record result.

Implementation:

- Add pre-submit guards.
- Do not click destructive or duplicate actions without a state check.
- Treat success modals as secondary evidence; verify resulting page/data state.

## Mixed Task

Split a mixed flow into subflows. Define the output of each subflow and the input of the next.

Example:

```text
API response -> store list -> export per store -> combine workbook -> DingTalk
```
