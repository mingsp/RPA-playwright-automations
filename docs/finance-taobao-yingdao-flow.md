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
8. Open `查看导出文件` and check whether the same bill range already has an export task.
9. If an existing task is generating, take over that task and wait; do not click `导出全部账单` again.
10. If an existing task is ready, click `下载`; do not create a new export.
11. If no same-range task exists after refreshing the records view, return to the export form and click `导出全部账单`.
12. In the export records table, find the row whose bill date range equals `<start> ~ <end>`.
13. Check the operation/status cell.
    - If it contains an anchor `下载`, click it.
    - If it contains a non-anchor `下载` or a generating status, wait 5 to 10 seconds, click `刷新页面`, and check again.
    - If the row is missing, wait 5 to 10 seconds, click `刷新页面`, and check again.
14. After the workbook downloads, keep only the required Taobao finance sheets and validate the bill date range.

## Migration Rules

- Do not treat an empty store filter as equivalent to all stores.
- Do not export unless the store filter value is confirmed as `全部`.
- Do not create a second same-range export while Taobao already has a matching task in `生成中`, `处理中`, or `下载中`.
- If a matching export is already available, download it directly instead of submitting another export.
- Do not identify the main bill page as the export records page. The records page must expose `刷新页面`, export-generation status, or a records table with the date range in the fourth column.
- Do not refresh the main page repeatedly while waiting for a download. Refresh only the export records view after the export has been submitted.
- Match the Yingdao table logic first. The migrated script also supports the current Taobao five-column export table, where the bill date range is shown in the second column and the operation cell is the final column.
