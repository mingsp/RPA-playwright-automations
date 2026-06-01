# Platform Worker Operations

Use this when a migrated automation is run by the SpanAI two-layer platform.

## 1. Two-Layer Model

The target production shape is:

```text
server control plane
  owns catalog, queue, schedules, run records, artifacts, visibility

trusted Windows worker
  owns Chrome login profile, Playwright execution, downloads, local delivery credentials
```

This model exists because merchant backend login state and visual debugging are local-machine concerns. The server should not need to hold browser cookies or operate invisible merchant pages.

## 2. Server Responsibilities

The server should:

- show business automation directories;
- enqueue runs from UI/API/schedule;
- assign queued work to authorized workers;
- store run status, logs, manifest, artifacts, and delivery summary;
- expose operations views for business and support users;
- remain control-only when real Playwright collection must happen on workers.

The server should not:

- launch local merchant Chrome for production collection;
- store DingTalk secrets unless intentionally configured as a secure server delivery node;
- contain local Windows paths in repo or UI;
- require business users to understand selectors or CDP.

## 3. Worker Responsibilities

The worker should:

- poll or receive queued tasks;
- verify it is allowed to run the task;
- use the intended local Chrome profile and Python environment;
- run the registered command;
- upload manifest, logs, and artifacts;
- mark success or failure;
- perform delivery if delivery credentials live locally.

The worker should preserve:

- Chrome login profile outside the repo and outside temporary install folders;
- `.env.local.ps1` or equivalent ignored local config;
- output and logs in configured run directories.

## 4. Configuration Split

Commit to Git:

- task id;
- business name;
- category/folder;
- command;
- resource locks;
- schedule;
- non-secret delivery route id.

Keep local or secure:

- Chrome profile path;
- Python executable path;
- worker token;
- DingTalk app secret;
- DingTalk target identifiers;
- merchant account information;
- output root.

## 5. Worker Update Flow

When code changes:

1. Pull both repositories or install the released package.
2. Reinstall dependencies only if dependency files changed.
3. Rebuild frontend only on server/control-plane updates.
4. Restart the server if platform code changed.
5. Restart the worker if script code, env, delivery config, or worker code changed.
6. Run a one-task smoke test.

Long-running processes do not automatically inherit changed environment variables.

## 6. Parallel Execution

Parallelism must be controlled by resource locks.

Examples:

| Resource | Why It Locks |
| --- | --- |
| `chrome-profile:default` | One visible Chrome profile can conflict across tasks. |
| `account:taobao` | Same merchant account may not support concurrent exports. |
| `output:finance` | Shared output folder can race downloads. |
| `dingtalk:finance-test` | Delivery limits or duplicate pushes. |

Tasks with unrelated resources can run together. Tasks sharing browser/account/output locks should queue.

## 7. Deployment Decision

Use direct server deployment for the control plane first:

- It is simpler to inspect and maintain during early rollout.
- It avoids bundling browser automation into a server that should not run merchant pages.
- It lets the team stabilize queue, records, and artifacts before packaging workers.

Use a Windows worker installer or launcher when non-developer colleagues need to run tasks:

- The installer sets up or checks the Python runtime.
- The worker keeps Chrome login state on that machine.
- The app can start server URL, token, and worker id from a local config screen or ignored file.
- Updates can later come from GitHub Releases or an internal update channel.

Do not containerize the visible browser worker as the first choice. Containers are useful for server services, but visible Chrome login automation is easier to operate on a trusted Windows desktop or dedicated execution PC.

## 8. Acceptance Run

A platform-worker automation is accepted when:

1. The server shows the task in the correct business directory.
2. A UI/API run creates a queued record.
3. A worker claims it.
4. The worker opens or reuses the intended local browser profile.
5. The script produces validated business output.
6. The worker uploads manifest/logs/artifacts.
7. Delivery succeeds when configured.
8. The server UI shows the final state without misleading "unconfigured" or stale status.

## 9. Operations Recovery

If a run fails:

- Browser/page failure: inspect worker screen and logs; do not retry blindly.
- Delivery failure after artifacts: retry delivery with existing artifacts after config fix.
- Worker offline: restart worker, then verify it can claim a one-task smoke run.
- Server queue stuck: check run status and worker token/config before creating another run.
- Repeated same failure: add a test or guard before the next real run.
