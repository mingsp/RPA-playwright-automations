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
1. Read business docs and XBot .dev/*.flow.json before coding.
2. Treat flow as the gold standard for existing business behavior.
3. Do not use secrets, group IDs, account info, or local paths found in flow files.
4. Use only the current user-provided delivery target and environment config.
5. Choose the implementation pattern based on this business, not on previous finance work.
6. Add idempotency for any submit/export operation.
7. Run real browser validation and verify real outputs.
8. Summarize completed capability, real-run evidence, issues, fixes, and next plan.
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
1. Read docs and .dev/*.flow.json first; produce a neutral flow mapping before coding.
2. Treat the XBot flow as the gold standard, but ignore secrets and old delivery targets inside it.
3. Build the Playwright implementation around this business workflow, including waits, popups, idempotency, and validation.
4. Register the task in the automation platform with business category, folder, schedule, resource locks, and delivery route.
5. Keep business UI copy free of selectors, CDP details, local paths, and technical caveats.
6. Run unit tests and at least one real platform-triggered run.
7. Verify business outputs and delivery, then summarize completed capability, run evidence, issues, fixes, and next plan.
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

## Issue Summary

```text
Date:
Business capability:

Completed:

Issues encountered:

Fixes:

Remaining plan:
```
