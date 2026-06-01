# Platform Delivery Acceptance

Use this reference when a migrated task is expected to run from the SpanAI automation platform and deliver files or data to DingTalk, a database, or another downstream system.

## Acceptance Is Two-Layer

In the current architecture:

- server control plane owns catalog, queue, run records, uploaded artifacts, and team visibility;
- local Windows Worker owns Chrome login state, Playwright execution, downloads, and often sensitive delivery config.

Do not assume the server can verify everything by itself. The acceptance run must prove the Worker can execute and report back.

## Required Platform Run Evidence

For every platform-managed task:

1. Trigger from UI or `/api/jobs/<job-id>/run`.
2. Confirm the server run changes from queued to running.
3. Confirm a Worker claims the task.
4. Confirm Playwright opens the expected local Chrome profile.
5. Confirm manifest is uploaded.
6. Confirm artifacts are uploaded.
7. Confirm the run status is correct.
8. Confirm the final business destination receives data if delivery is in scope.

For export tasks, a local file without a platform run is not enough. A platform run without real files is also not enough.

## Delivery Target Rules

Registry files may declare:

```yaml
delivery_target: finance-test-dingtalk
```

This is a non-secret route id only.

Actual delivery values must stay outside Git:

- DingTalk Client ID/AppKey.
- DingTalk Client Secret/AppSecret.
- chatId.
- openConversationId.
- RobotCode.
- webhook token.
- database credentials.

## DingTalk File Delivery Decision

Use this order:

1. If `chatId` file delivery has been tested for the target group, use it.
2. If enterprise robot delivery is required, verify `RobotCode` and `openConversationId` with a small file first.
3. If robot API says `invalid.openConversationId` or `robot 不存在`, stop changing code and re-check DingTalk app/robot configuration.
4. Never copy target group settings from XBot flow packages unless the user explicitly provides them for the current test.

## Failure Handling

If collection succeeds but delivery fails:

- keep the run failed so the business handoff does not silently miss delivery;
- inspect whether artifacts were uploaded;
- retry delivery with the generated files instead of rerunning browser collection;
- update delivery configuration and restart the Worker if it is a long-running process;
- run the next full platform task only after the small delivery test succeeds.

## UI Status Expectations

Business-facing UI should show:

- the delivery channel name when a task has a configured route;
- pending configuration only when neither server settings nor Worker/local settings are configured;
- generated artifact count even when delivery fails;
- clear error text from the delivery provider.

Avoid showing "待配置文件推送" after a verified local-worker delivery configuration exists.

## Do Not Commit

Do not commit:

- `.env.local.ps1`;
- SQLite data;
- generated files;
- downloaded workbooks;
- logs containing tokens or local paths;
- screenshots containing chat ids, openConversationIds, app secrets, or account names.
