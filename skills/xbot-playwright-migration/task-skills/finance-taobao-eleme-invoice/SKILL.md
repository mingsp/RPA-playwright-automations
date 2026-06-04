---
name: finance-taobao-eleme-invoice-task
description: Use when maintaining or using lessons from the Taobao/Eleme finance invoice migration, including XBot flow facts, monthly invoice submission rules, Playwright mappings, account restore risks, and production-readiness checks.
---

# Finance Taobao Eleme Invoice Task Skill

Use this task skill when migrating or maintaining the Taobao/Eleme finance invoice workflow.

## Task Shape

- Domain: finance invoice.
- Business id: `finance-taobao-eleme-invoice`.
- Task directory: `packages/finance-processing/finance_automation/tasks/taobao_eleme_invoice/`.
- Registry: `registry/finance/invoice/finance-taobao-eleme-invoice.yaml`.
- Source of truth: Yingdao/XBot `.dev/*.flow.json` and referenced Python scripts.
- Pattern: visible browser page operation with response listening, not file export.

## Gold-Standard Business Rules

- Run monthly on the 15th and open invoices for the previous natural month.
- Process all three invoice projects before account restore:
  - technical service fee;
  - store promotion fee;
  - call-order/value-added service.
- Select digital electronic ordinary invoice only.
- Enable invoice remark.
- Read invoice titles from the title-list API response, not from a hard-coded static list.
- Skip a title when the month has no data or remaining invoice amount is zero.
- Submit only once per project, title, and month in one run.
- Route Baoji titles to the Baoji email config; route all other titles to the default email config.
- Never reuse XBot historical emails, account values, DingTalk ids, robot ids, or local paths.

## Playwright Mapping

- Use a trusted visible Chrome/CDP profile.
- Treat login state as a precondition whenever possible.
- Register the invoice-title response listener before triggering the title dropdown.
- Verify iframe/business route readiness before page actions.
- Click project entry, select ordinary invoice, enable remark, fill title, choose month, wait for amount, then either skip or submit.
- For store promotion fee, handle the additional invoice-rule agreement before submission.
- For submit success, wait for the success state or "open another invoice" entry before continuing.
- Record per-project and per-title status in the manifest.

## Production Gaps To Check

- Can go production now: no, not as a strict unattended production task.
- Account restore can trigger SMS or environment-risk verification. Do not repeatedly automate login.
- A run whose invoice projects all succeed can still be marked failed if the final personal-account restore fails.
- Strict unattended production requires a confirmed account strategy: stable trusted profile, manual login precheck, manual restore, dedicated worker/profile, or official authorization path.
- First production run for a new monthly window should be watched by a human.
- Keep registry disabled until platform scheduling, resource locks, and account strategy are accepted.

## Production Config To Replace

- Replace test default invoice email with the approved production default recipient.
- Replace test Baoji invoice email with the approved production Baoji recipient.
- Put total account username/password in ignored Worker config only.
- Put restore account username/password in ignored Worker config only.
- Set a total-account display hint for readiness checks when the browser is already on the total account.
- Keep Chrome profile, cookies, env files, source materials, videos, logs, and generated invoices out of GitHub.

## Reusable Pitfalls

- Do not browser-guess the flow just because opening an invoice looks simple.
- Do not select special invoice; only ordinary invoice is valid for this task.
- Do not submit zero remaining amount.
- Do not treat "no data" as a project failure.
- Do not restore the personal account before all three projects finish.
- Do not retry login loops after risk verification.

## Validation Evidence Expected

- Unit tests for previous-month calculation, project order, email routing, title parsing, zero/no-data skip, and account restore boundary.
- Real browser run showing all three projects iterate the title list.
- At least one historical invoiceable month proving submit and email delivery.
- Manifest that distinguishes business project status from account-restore status.
- Secret scan before commit.
