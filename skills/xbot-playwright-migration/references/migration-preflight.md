# Migration Preflight

Use this before writing code for any Yingdao/XBot/RPA to Playwright migration. The goal is to remove ambiguity before browser work starts.

## 1. Source Artifact Gate

Classify the available source material:

| Source | How To Use |
| --- | --- |
| Complete XBot package | Primary source. Read `.dev/*.flow.json`, referenced Python, variables, loops, and delivery steps first. |
| Operation video | Secondary source. Use after flow analysis to confirm visual timing, popup behavior, and page layout. |
| Manual business description | Use when no XBot package exists. Turn it into a step map and ask for missing states before coding. |
| Existing Playwright script | Treat as implementation evidence, not business truth. Compare it against the source flow. |

Do not start live-page trial and error when a complete flow package exists.

## 2. Business Definition Gate

Record the task in business language:

- Business domain: finance, realtime, T-1, order, store, product, reconciliation, report, or other.
- Platform scope: one platform or multiple platforms.
- Trigger: manual, scheduled, retry, realtime event, or operator action.
- Window rule: previous week, previous day, current day, fixed date, no date, or API-driven.
- Scope rule: all stores, selected stores, city, account, brand, shop type, or business group.
- Output: workbook, zip, CSV, API rows, database rows, DingTalk message, file delivery, or mixed.
- Delivery: DingTalk group, database, local confirmation, downstream API, or no delivery.
- Completion evidence: file count, row count, date range, sheet names, field schema, delivery message, database rows, or platform run status.

If any of date/window, store/account scope, output, or delivery is unclear, stop and clarify before coding.

## 3. Sensitive Data Gate

Treat these values as toxic even if they appear inside XBot flow files:

- DingTalk `chatId`, `openConversationId`, webhook token, app key, app secret, robot code.
- Merchant account names, passwords, cookies, screenshots with identifiers.
- Local disk paths, user names, browser profile paths, download directories.
- Server IPs, worker tokens, database credentials.

Use only current-run configuration supplied by the user through ignored local config or environment variables. In GitHub, commit route ids and examples only, never real identifiers.

## 4. Flow Map Gate

Before implementation, produce this map:

```text
Step | Source node/video | Business action | Playwright action | Wait condition | Validation | Exception path
```

Every row should answer:

- What state must exist before the action?
- What exact business fact changes after the action?
- What popup, retry, empty state, or slow state can happen?
- What proof shows the step succeeded?
- What must not happen twice?

If the flow has embedded Python, classify each script:

| Python Role | Migration Treatment |
| --- | --- |
| Fetch store/account metadata | Reimplement as typed helper or API/listener step. |
| Listen to browser API responses | Use Playwright response events and schema validation. |
| Transform files | Move into package processing module with tests. |
| Select table rows | Preserve matching logic by business keys, not row index. |
| Send DingTalk message/file | Replace with platform delivery route and environment config. |
| Local helper only | Keep only if still needed in Playwright. |

## 5. Pattern Gate

Choose one primary pattern:

- Fresh export: the Playwright task is responsible for submitting the export, then polling and downloading.
- Resume export: an existing same-scope remote job may be adopted.
- API listening: data comes from network responses after page actions.
- Page operation: the script changes platform state once and verifies it.
- Mixed workflow: split into subflows with explicit handoff data.

Do not import a previous task's pattern without proving the current flow needs it.

## 6. Platform Handoff Gate

If the task should later be managed by SpanAI Automation Platform, ordinary migration developers prepare a handoff proposal. Platform owners perform the actual platform integration.

Define:

- Business directory and folder.
- Task id and display name.
- Owner/business group.
- Schedule.
- Resource locks: Chrome profile, platform account, output directory, API quota, database table.
- Delivery route id.
- Worker requirements: Windows browser, local login, server-only control plane, or server execution.
- Required local environment keys, without values.

Business-facing pages must not display selectors, CDP ports, local paths, secrets, or implementation caveats.

## 7. Acceptance Gate

Before coding, write the acceptance sentence:

```text
This migration is done when <trigger> produces <business output> for <scope/window>, the result passes <validation>, and <destination> receives <delivery result>.
```

Examples:

- A weekly finance migration handoff is done when a local run produces the expected final files for the target period, validation passes, delivery is tested if in scope, and the platform handoff proposal is complete.
- A realtime order monitor handoff is done when the local runner captures the required response fields, writes or outputs validated rows without duplicate processing, and the handoff proposal lists schedule, resources, and destination type.

This sentence becomes the final test target.

## 8. Stop Conditions

Stop before coding when:

- The only source is a vague video and the business owner can provide the full XBot package.
- Date/window or store/account scope is unclear.
- Delivery target is not provided for a delivery test.
- The task may submit duplicate business operations and no idempotency rule exists.
- The target requires a login state that the current worker/browser cannot access.
- The requested repo commit would include local paths or secrets.
