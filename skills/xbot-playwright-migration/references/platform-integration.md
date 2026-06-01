# Platform Handoff

Use this when a migrated task will eventually be operated from the SpanAI automation platform. Ordinary migration developers should prepare a platform handoff proposal; the platform owner integrates it into `automation-platform`.

Do not edit `automation-platform` unless the user explicitly asks for platform-owner work.

## Task Placement Proposal

Describe each migrated task as a business capability:

- `category`: finance, realtime, t1, operations, reports, or another business domain.
- `folder`: a stable business folder under that category.
- `name`: business-facing task name, not a technical script name.
- `description`: what business output the task produces.
- `schedule`: manual, weekly, daily, hourly, or disabled until accepted.
- `resources`: browser profile, merchant account, output folder, database, or delivery channel locks.

Do not put selectors, local paths, token names, CDP details, or troubleshooting caveats in the primary business UI.

Recommended handoff artifact:

```text
Platform handoff:
- task id:
- category/folder:
- business name:
- owner:
- schedule:
- command:
- required local env keys:
- resource locks:
- delivery route type:
- output artifacts:
- validation summary:
```

## Delivery Routing

Treat delivery as task configuration:

1. Declare a non-secret `delivery_target` id in the registry only when the task has a default route.
2. Store real DingTalk app credentials, group ids, open conversation ids, webhooks, and database credentials only in ignored local config or environment variables.
3. Let each task bind to the correct target because different business outputs may go to different groups, databases, or downstream systems.
4. Never reuse delivery targets found in XBot flow packages unless the user explicitly provides them for the current test.
5. In two-layer deployments, remember that the local Worker may own the real delivery config; the server control plane may only know the non-secret route id.

For detailed delivery acceptance, read `references/platform-delivery-acceptance.md`.

## Execution Evidence

For migration developer handoff, record evidence from the local run:

- local run command;
- business period or input scope;
- produced artifact count and names;
- validation summary;
- delivery status if delivery was part of local testing;
- issue and fix if the first run failed.

For platform-owner acceptance, record evidence from the platform run:

- run id or timestamp;
- business period or input scope;
- produced artifact count and names;
- delivery status;
- validation summary;
- issue and fix if the first run failed.

Clear local execution records only when the user asks; do not hide failures during migration.

If files were generated but delivery failed, first retry delivery with the generated artifacts. Do not rerun browser collection unless the files themselves are wrong.

## Parallel Execution

Use resource locks to decide what can run at the same time:

- Tasks sharing one Chrome profile or one merchant account should not run concurrently.
- Independent platforms, accounts, or pure data-processing steps may run concurrently.
- Export tasks should submit/adopt remote jobs first, then poll asynchronously when the business platform supports it.

Parallelism is a platform scheduling concern handled by the platform owner; each script should still be idempotent and safe when retried.
