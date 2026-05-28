# Migration Patterns

Pick the pattern based on the business workflow. Do not force all tasks into the finance export pattern.

## Export Task

Use for report downloads, statements, bills, settlement exports, and zip/excel outputs.

Flow:

1. Open page.
2. Apply business filters.
3. Query/search.
4. Check existing export records for the same business scope.
5. Submit export only when no valid existing task exists.
6. Poll records by status.
7. Download when ready.
8. Validate and transform file.
9. Deliver or record artifacts.

Implementation:

- Use `submit_*_export` to submit or adopt the remote job.
- Return `PendingExport`.
- Use `collect()` to poll/download/process.
- Keep independent platforms asynchronous where possible.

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
