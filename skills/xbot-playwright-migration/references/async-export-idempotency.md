# Async Export Idempotency

Use this for export tasks where a remote platform generates files asynchronously.

## Pick The Correct State Machine

Use the fresh-submit state machine when the business rule says the new Playwright task is responsible for creating the export, such as a weekly scheduled finance run.

```text
filters_ready
  -> submit_once
  -> submitted
  -> records_opened
  -> generating: poll
  -> ready: download
  -> downloaded: validate/process
  -> failed_or_timeout: report
```

Use the precheck state machine only for resume/retry cases or platforms where the business rule explicitly says same-scope historical export jobs should be reused.

```text
filters_ready
  -> records_checked
  -> existing_ready: download
  -> existing_running: poll
  -> no_existing: submit_once
  -> submitted: poll
  -> ready: download
  -> downloaded: validate/process
  -> failed_or_timeout: report
```

## Rules

- Do not check existing records before creating a fresh scheduled export unless the source flow or business rule requires it.
- After the script has submitted an export, never submit the same scope again in the same run; adopt and poll the submitted record.
- Match records by business scope, not just visible text. Include date range, store scope, account/platform, and report type when available.
- Existing `generating`, `processing`, `downloading`, or disabled `download` means adopt and wait.
- Existing clickable `download` means download it; do not create another export.
- Only submit a new export after the records view is checked and refreshed enough to avoid stale state.
- Do not click download during a precheck if another platform may later change the browser download directory.
- Set the platform download directory immediately before the actual download click.
- Detect file completion by temp suffix and stable size, not by a fixed sleep.
- Keep a long timeout for large files; fail with a clear business message instead of retrying endlessly.

## Common Bugs

- Re-clicking export while a previous same-scope task is generating.
- Refreshing the main page instead of the export-records page.
- Treating stale failed rows as final when a newer running/ready row exists.
- Clicking a ready download during precheck and saving it into another platform's download folder.
- Matching only by date when store/report type also matters.

## Evidence To Record

- Whether the task was newly submitted or adopted.
- Matched record date/scope/status if available.
- Downloaded file name and size.
- Validation summary.
