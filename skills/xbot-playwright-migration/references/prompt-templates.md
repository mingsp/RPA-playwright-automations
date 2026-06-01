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
1. First run the migration preflight and produce a neutral flow map.
2. Read business docs and XBot .dev/*.flow.json before coding.
3. Treat flow as the gold standard for existing business behavior.
4. Read the pitfall ledger and docs/rpa-migration-pitfalls-and-solutions.md, then explicitly guard against relevant known pitfalls.
5. Do not use secrets, group IDs, account info, or local paths found in flow files.
6. Use only the current user-provided delivery target and environment config.
7. Choose the implementation pattern based on this business, not on previous finance work.
8. Add idempotency for any submit/export operation.
9. Run real browser validation and verify real outputs.
10. Summarize completed capability, real-run evidence, issues, fixes, and next plan.
```

## Platform-Managed Migration Request

```text
Use $xbot-playwright-migration to migrate this Yingdao/XBot RPA task into the SpanAI automation platform.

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
2. Read docs and .dev/*.flow.json first; produce a neutral flow mapping before coding.
3. Treat the XBot flow as the gold standard, but ignore secrets and old delivery targets inside it.
4. Read the pitfall ledger and docs/rpa-migration-pitfalls-and-solutions.md, then list which historical pitfalls apply to this task.
5. Build the Playwright implementation around this business workflow, including waits, popups, idempotency, and validation.
6. Register the task in the automation platform with business category, folder, schedule, resource locks, and delivery route.
7. Keep business UI copy free of selectors, CDP details, local paths, and technical caveats.
8. Run unit tests and at least one real platform-triggered run.
9. Verify business outputs and delivery, then summarize completed capability, run evidence, issues, fixes, and next plan.
```

## Implementation Plan Output

```text
Business model:
- Inputs:
- Flow steps:
- Waiting conditions:
- Outputs:
- Validation:
- Failure states:
- Platform placement:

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
8. 如果有通用经验，确认 xbot-playwright-migration 的 pitfall-ledger 或 prompt-templates 已更新。
9. 确认 GitHub 账号是 202010917129。

如果检查通过：
1. 分别提交 RPA-playwright-automations 和 RPA-automation-platform 中和本任务相关的改动。
2. commit message 使用清晰的英文动词开头，例如 feat/docs/fix/test。
3. 推送到当前业务分支。
4. 最后告诉我：提交哈希、分支名、测试结果、是否有未提交文件、PR 链接。

如果检查不通过，不要提交，先告诉我原因。
```
