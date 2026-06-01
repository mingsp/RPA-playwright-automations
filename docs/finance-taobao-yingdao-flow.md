# Taobao Finance Yingdao Flow Mapping

This document records the Yingdao flow that is treated as the source of truth for the Taobao Flash finance export migration.

## Gold Standard Flow

1. Open Taobao Flash finance export page.
2. Calculate the target bill range.
   - Weekly task: previous complete Monday to Sunday.
   - Example: if the task is run on Wednesday 2026-05-27, export 2026-05-18 to 2026-05-24.
3. Click the bill date range input.
4. Select the target start date and end date through the date picker.
5. Click the store filter labeled `门店名称`.
6. Click the dropdown option `全部`.
7. Click `搜索`.
8. Click `导出全部账单`.
9. Open `查看导出文件`.
10. In the export records table, find the row whose task type is `全部账单导出` and whose bill date range equals `<start> ~ <end>`.
11. Check the operation/status cell.
    - If it contains an anchor `下载`, click it.
    - If it contains a non-anchor `下载` or a generating status, wait 5 to 10 seconds, click `刷新页面`, and check again.
    - If the row is missing, wait 5 to 10 seconds, click `刷新页面`, and check again.
12. After the workbook downloads, keep only the required Taobao finance sheets and validate the bill date range.

## Migration Rules

- Do not treat an empty store filter as equivalent to all stores.
- Do not export unless the store filter value is confirmed as `全部`.
- For the scheduled weekly finance task, do not start by checking historical export records. The production meaning is that the Playwright task submits the weekly export once, then waits in the records view.
- Do not create a second same-range export after this run has already submitted one. If the submitted task is in `生成中`, `处理中`, or `下载中`, keep polling it.
- Do not identify the main bill page as the export records page. The records page must expose `刷新页面`, export-generation status, or a records table with the date range in the fourth column.
- Do not refresh the main page repeatedly while waiting for a download. Refresh only the export records view after the export has been submitted.
- Match the Yingdao table logic first. The migrated script also supports the current Taobao export table, where `全部账单导出`, the bill date range, generation status, and `下载` action are displayed in the visible row.
- Use request-level date validation when clicking `导出全部账单`; the submitted request must cover the target Monday 00:00:00 through Sunday 23:59:59.
