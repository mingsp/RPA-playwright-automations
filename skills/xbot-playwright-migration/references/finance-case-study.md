# Finance Case Study

This is an example, not the default workflow for every business migration.

## Scope

Three finance sources were migrated first:

- Taobao Flash: export weekly store bills, keep required sheets, validate date range and row counts.
- JD Seconds: export zip, extract the single workbook, validate billing period.
- Douyin Laike: export workbook and deliver.

The business rule was previous complete Monday to Sunday for all three platforms.

## Important Lessons

- XBot flow files were more precise than videos for click order and waiting behavior.
- Taobao had to select all stores before export.
- Taobao export records had multiple same-date rows; ready rows must be preferred over stale generating rows.
- Large exports require polling the remote records view, not blocking on immediate download.
- Same-scope export tasks must be adopted instead of recreated.
- Precheck must not click download because another platform can change the browser download directory before the file lands.
- The actual download click must happen in the collect phase after setting the platform-specific download directory.
- File validation must check business content, such as date ranges, required sheets, and row counts.

## Reusable Pattern

Use this case as the reference for export-style tasks only:

```text
set filters -> search -> check existing records -> submit only if needed -> poll -> download -> validate -> deliver
```

Do not apply Taobao sheet names, JD zip rules, or Douyin selectors to unrelated businesses.
