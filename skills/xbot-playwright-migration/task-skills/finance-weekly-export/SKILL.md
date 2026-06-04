---
name: finance-weekly-export-task
description: Use when maintaining or using lessons from the finance weekly export migration for Taobao Flash, JD Seconds, and Douyin Laike, including previous-week date rules, submit/collect exports, download-center polling, workbook validation, DingTalk delivery, and platform-worker acceptance.
---

# Finance Weekly Export Task Skill

Use this task skill when migrating or maintaining the completed finance weekly export workflow.

## Task Shape

- Domain: finance weekly billing.
- Business id: `finance-weekly-export`.
- Task directory: `packages/finance-processing/finance_automation/tasks/weekly_export/`.
- Registry: `registry/finance/weekly-billing/finance-weekly-export.yaml`.
- Pattern: multi-platform async export, download, workbook validation, artifact delivery.
- Platforms: Taobao Flash, JD Seconds, Douyin Laike.

## Gold-Standard Business Rules

- Export the previous complete Monday-to-Sunday week.
- Use the same target week across all platforms.
- Taobao must select all stores and export the all-bill file, not a single-day or summary file.
- JD may download a compressed package and must extract the expected workbook.
- Douyin requires the configured business group id from local environment.
- Final artifacts must be validated before delivery.
- DingTalk delivery must use the current verified target config, never XBot historical group or robot values.

## Playwright Mapping

- Use the trusted local Chrome profile through the Windows Worker.
- Split export work into two phases:
  - submit exports for independent platforms;
  - collect/poll/download after submissions exist.
- Do not pre-download old Taobao export records for a scheduled fresh export.
- For Taobao, set filters, confirm all stores, click search, submit export, then poll the download center.
- Match download-center rows by date range, report type, status, and operation cell.
- Validate downloaded files by file type, date range, required sheets, and readable workbook content.
- Preserve artifacts when delivery fails; do not rerun browser collection for delivery-only failures.

## Reusable Pitfalls

- Waiting only for visible text such as `账单时间` can fail when iframe routing changes.
- Taobao download center can contain old records and wrong report types.
- One slow platform should not block other platforms from submitting exports.
- Browser download events do not prove the final file is complete.
- Douyin export records can hit platform capacity and may need cleanup rules.
- Platform success requires worker execution, artifact upload, and delivery proof, not only local script success.

## Production Acceptance

- Can go production now: yes, after production Worker config is present.
- Platform can dispatch the task.
- Local Worker claims and executes it with the trusted browser profile.
- All three platform files are produced and validated.
- Artifacts are uploaded to the control plane.
- Delivery succeeds through the configured DingTalk route.
- Registry resource locks protect shared accounts, Chrome profile, and output scope.

## Production Config To Replace

- Use the stable Worker Chrome profile with Taobao, JD, and Douyin login state.
- Set the production Douyin business group id in ignored Worker env/config.
- Set the production DingTalk delivery target in ignored Worker env/config.
- Optionally set the production finance output root.
- Restart the Worker after changing env, delivery config, or Chrome profile settings.
- Keep cookies, generated workbooks, logs, local paths, group ids, tokens, and webhooks out of GitHub.

## Validation Evidence Expected

- Unit tests for previous-week date logic, download matching, file completion, workbook processing, and platform-specific record handling.
- A full worker/platform run with uploaded artifacts.
- A real small-file or final-file delivery proof.
- Secret scan before commit.
