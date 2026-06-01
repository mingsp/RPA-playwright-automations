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
- The final Taobao weekly flow submits the export first, then opens the download center. Prechecking historical records first caused route/state problems and contradicted the weekly business workflow.
- A single text wait such as `账单时间` was not reliable enough. The script must wait for the full bill form state: date inputs, search action, and export action.
- The Taobao export request payload must be validated because visible date inputs are not enough evidence.
- Taobao export records had multiple same-date rows and different task types; the weekly file must match `全部账单导出` plus the target week.
- Large exports require polling the remote records view, not blocking on immediate download.
- Same-scope export tasks must be adopted after this run submits them; do not create duplicates while they are generating.
- Precheck must not click download because another platform can change the browser download directory before the file lands.
- The actual download click must happen in the collect phase after setting the platform-specific download directory.
- File validation must check business content, such as date ranges, required sheets, and row counts.
- DingTalk delivery must be validated with a real file. The currently verified path is media upload plus `chatId`; robot delivery requires a verified RobotCode and group binding.

## Reusable Pattern

Use this case as the reference for export-style tasks only:

```text
set filters -> search -> submit once when business requires fresh export -> poll records -> download -> validate -> deliver
```

Do not apply Taobao sheet names, JD zip rules, or Douyin selectors to unrelated businesses.

For the full closure record, see `references/finance-closure-lessons.md`.
