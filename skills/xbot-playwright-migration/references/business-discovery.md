# Business Discovery

Use this to turn a business migration request into an implementation-ready model. Keep this model business-facing; selectors, CDP ports, local paths, and secrets belong elsewhere.

## Required Answers

| Area | Required Answer | Example Choices |
| --- | --- | --- |
| Business domain | What workstream owns the task? | finance, realtime, T-1, order, store, report |
| Platform scope | Which merchant/backend platforms are included? | Taobao, JD, Douyin, Meituan, internal system |
| Source artifact | What proves the current behavior? | XBot package, flow file, video, manual SOP |
| Trigger | How does the task start? | manual, scheduled, retry, event-driven |
| Window rule | What time/data period is collected? | previous complete week, previous day, current day, custom range |
| Scope rule | Which entities are included? | all stores, selected stores, city, account, group, campaign |
| Output | What result is produced? | workbook, zip, rows, database write, DingTalk file/message |
| Delivery | Where does the result go? | target group, database, downstream API, local confirmation |
| Acceptance evidence | How do we know it is done? | file count, sheet list, date validation, row count, message id |

## Clarification Priorities

Ask only what cannot be discovered from docs, XBot flow, local code, or real page state.

Highest priority:

- What business output must be trusted by downstream teams?
- Which date/window and store/account scope are correct?
- What makes the run complete from the business user's point of view?
- What must never happen twice, such as duplicate export, duplicate submit, or duplicate message?
- Which errors require manual intervention instead of retry?

Lower priority:

- Exact UI wording when the flow file already identifies the selector/action.
- One-off visual timing that can be measured during real browser validation.
- Implementation preferences that do not affect business output.

## Output Model

Record each migrated task as:

```text
Task:
Business owner:
Trigger:
Schedule:
Platforms:
Inputs:
Scope:
Steps:
Waiting conditions:
Outputs:
Validation rules:
Failure states:
Retry/idempotency:
Delivery:
Platform placement:
```

## Acceptance Sentence

Finish discovery with one sentence:

```text
This task is accepted when <trigger> collects <scope/window> from <platforms>, validates <output>, and delivers <result> to <destination>.
```

If the sentence cannot be written clearly, implementation is premature.
