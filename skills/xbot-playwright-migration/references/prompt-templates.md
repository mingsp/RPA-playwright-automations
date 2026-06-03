# Prompt Templates

Use these prompts to reduce repeated clarification in future migrations.

## Standard Migration Request

```text
Use $xbot-playwright-migration to migrate this Yingdao/XBot RPA task to Playwright.

Business target:
- Business domain:
- Platform(s):
- Source package path:
- Related docs:
- Video path, if any:
- Existing logged-in Chrome/CDP:
- Output requirement:
- Delivery target for this test:
- Schedule/window rule:

Requirements:
1. First run the migration preflight and produce a node-level Gold Standard SOP.
2. Read business docs and XBot .dev/*.flow.json before coding.
3. Treat flow as the gold standard for existing business behavior.
4. Read the pitfall ledger and docs/rpa-migration-pitfalls-and-solutions.md, then explicitly guard against relevant known pitfalls.
5. Do not write Playwright business code, open the live page for workflow discovery, or change selectors until the SOP is complete and confirmed.
6. The SOP must include flow file, node id/name/type, page/modal/frame state, exact action, click target, input/select value, wait time or condition, success proof, exception path, referenced Python, Playwright mapping, and allowed deviation.
7. If live browser behavior later differs from the SOP, stop at the first mismatch, capture focused diagnostics, compare against the SOP, then change only the mismatched step.
8. Do not use secrets, group IDs, account info, or local paths found in flow files.
9. Use only the current user-provided delivery target and environment config.
10. Choose the implementation pattern based on this business, not on previous finance work.
11. Add idempotency for any submit/export operation.
12. Run local real browser validation and verify real outputs.
13. Prepare the handoff package required by docs/migration-deliverable-standard.md.
14. Summarize completed capability, real-run evidence, issues, fixes, and next plan.
```

## Platform Handoff Migration Request

```text
Use $xbot-playwright-migration to migrate this Yingdao/XBot RPA task and prepare a handoff package for the SpanAI automation platform owner.

Business target:
- Business domain:
- Platform(s):
- Source XBot package path:
- Related docs:
- Video path, if any:
- Expected output:
- Delivery target for this test:
- Schedule/window rule:
- Platform folder/category:

Required process:
1. Run migration preflight and write the acceptance sentence before coding.
2. Read docs and .dev/*.flow.json first; produce a node-level Gold Standard SOP before coding.
3. Treat the XBot flow as the gold standard, but ignore secrets and old delivery targets inside it.
4. Read the pitfall ledger and docs/rpa-migration-pitfalls-and-solutions.md, then list which historical pitfalls apply to this task.
5. Do not implement or explore the live page until the SOP records exact actions, click targets, wait conditions, success proofs, exception paths, and referenced Python.
6. Build the Playwright implementation around this business workflow, including waits, popups, idempotency, and validation.
7. Prepare a non-secret platform handoff proposal with business category, folder, schedule, resource locks, command, and delivery route type.
8. Do not modify automation-platform unless the user explicitly asks for platform-owner integration.
9. Keep business-facing copy free of selectors, CDP details, local paths, and technical caveats.
10. Run unit tests and at least one local real browser run.
11. Verify business outputs and delivery, then summarize completed capability, run evidence, issues, fixes, handoff package, and next plan.
```

## Gold Standard Correction Prompt

Use this when a migration conversation starts guessing page behavior, changing selectors repeatedly, refreshing without state changes, or writing code before the XBot flow is fully mapped.

```text
Stop the current exploratory implementation.

This is an XBot/Yingdao migration, not a new web automation built by guessing. The XBot flow package is the business gold standard.

Immediately return to:
- skills/xbot-playwright-migration/SKILL.md
- skills/xbot-playwright-migration/references/xbot-flow-analysis.md
- skills/xbot-playwright-migration/references/pitfall-ledger.md
- the task source_materials/xbot_package .dev/*.flow.json files
- every Python script referenced by those flow files

Until I confirm the Gold Standard SOP:
- do not continue Playwright business implementation;
- do not change selectors;
- do not repeatedly refresh or click through the live page;
- do not use video as the primary source;
- do not change the XBot operation order.

Produce a node-level Gold Standard SOP with this table:

Order | Flow file | XBot node id/name | Node type | Page/modal/frame state | Exact action | Click target | Input/select value | Wait time or wait condition | Success proof | Exception/popup handling | Referenced Python | Playwright mapping | Allowed deviation

Every row must be traceable to .flow.json, referenced Python, or a clearly marked video confirmation. Include fixed waits, loops, retry counts, modal handling, iframe timing, variable sources, and stop conditions. If the live page later differs from the SOP, stop at the first mismatch, capture focused diagnostics, compare with the SOP, and change only that step.
```

## Implementation Plan Output

```text
Business model:
- Inputs:
- Gold Standard SOP:
- Waiting conditions:
- Outputs:
- Validation:
- Failure states:
- Platform handoff proposal:

Implementation:
- Files/modules:
- Tests:
- Real-run command:
- Delivery:
- Risks:
```

## Preflight Output

```text
Source artifacts:
Business acceptance sentence:
Flow files reviewed:
Referenced Python reviewed:
Task pattern:
Known pitfalls that apply:
Sensitive values to isolate:
Open questions before coding:
```

## Migration Deliverable Output

```text
Branch:
Local run command:
Test command and result:
Real-run evidence:
Business migration doc:
Pitfall ledger update:
Script entrypoint:
Task directory:
Manifest/output summary:
Platform handoff proposal:
Required local environment keys:
Remaining risks:
```

## Issue Summary

```text
Date:
Business capability:

Completed:

Issues encountered:

Fixes:

Reusable pitfalls/lessons:

Remaining plan:
```

## GitHub Submission Prompt

Use this only after the user explicitly authorizes Codex to submit code.

```text
你必须帮我提交本次代码到 GitHub。

提交前请完成：
1. 检查两个仓库的 git status。
2. 检查本次改动是否只包含本任务相关代码、文档和测试。
3. 检查不要提交 .env.local.ps1、data、outputs、下载文件、日志、真实业务文件。
4. 扫描本次 staged diff，确认没有本机路径、账号、钉钉密钥、群 ID、Token、Webhook、Worker Token。
5. 运行相关测试。
6. 确认当前业务迁移文档已更新。
7. 确认 docs/rpa-migration-pitfalls-and-solutions.md 已记录本次遇到的问题和最终解决方案；如果没有新增通用坑，业务迁移文档里要写明。
8. 确认 docs/migration-deliverable-standard.md 要求的交付物已齐全。
9. 如果有通用经验，确认 xbot-playwright-migration 的 pitfall-ledger 或 prompt-templates 已更新。
10. 确认 GitHub 账号是 202010917129。

如果检查通过：
1. 分别提交 RPA-playwright-automations 和 RPA-automation-platform 中和本任务相关的改动。
2. commit message 使用清晰的英文动词开头，例如 feat/docs/fix/test。
3. 推送到当前业务分支。
4. 最后告诉我：提交哈希、分支名、测试结果、是否有未提交文件、PR 链接。

如果检查不通过，不要提交，先告诉我原因。
```
