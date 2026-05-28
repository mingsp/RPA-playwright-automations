# XBot Flow Analysis

Use the XBot package as the gold standard for existing business migrations.

## Read Order

1. List `.dev/*.flow.json`.
2. Identify the main flow and any subflow names.
3. Inspect node order, labels, conditions, retries, loops, and variable assignments.
4. Open referenced Python scripts and custom code.
5. Search for browser selectors, URLs, API listeners, file paths, chat targets, and output handling.
6. Compare against videos only after the flow is understood.

## What To Extract

- Page URLs and route transitions.
- Click/type/select targets with visible labels and fallback selectors.
- Waits: explicit wait nodes, status polling, sleeps, modal checks.
- Business variables: date ranges, store names, task IDs, file names, response fields.
- Branches: popup handling, empty data, generation failure, login/captcha.
- External actions: DingTalk send, local file copy, Python transforms, API requests.

## Sensitive Data Rule

Flow files may include real production targets. Treat these values as toxic:

- DingTalk group IDs, chat IDs, open conversation IDs, webhook tokens.
- App keys, secrets, robot codes, access tokens.
- Local machine paths and user names.
- Account names, passwords, cookies, downloaded files.

Use them only to infer that a delivery step exists. Replace with current user-provided config or environment variables.

## Flow Mapping Output

Produce a neutral map:

```text
Step | XBot node | Business action | Playwright action | Wait condition | Validation
```

Do not start coding until this map explains the happy path and the known exception paths.
