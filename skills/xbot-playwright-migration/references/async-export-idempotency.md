# Async Export Idempotency

Use this for export tasks where a remote platform generates files asynchronously.

## Required State Machine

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

- Check existing records before creating a new export.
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
