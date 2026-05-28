# Business Discovery

Use this before implementation to avoid turning one migration case into a hard-coded template.

## Required Answers

- Business domain: finance, realtime, T-1, orders, stores, inventory, reports, or other.
- Platform scope: Taobao, JD, Douyin, Meituan, or another merchant/backend system.
- Source artifact: XBot package, video, manual description, or new workflow.
- Output: Excel, zip, API rows, database rows, DingTalk files/messages, dashboard state.
- Schedule: manual, weekly, daily, hourly, realtime, or event-driven.
- Date/window rule: previous week, previous day, current period, custom range, no date.
- Account/profile: existing logged-in Chrome, new server account, or cookie/session import.
- Delivery target: local directory, DingTalk group, later platform integration.
- Acceptance evidence: file names, sheet names, row counts, date validation, response fields, screenshots, or message IDs.

## Migration Questions

Ask only what cannot be discovered from docs, flow files, or local code:

- Which business data must be trusted by downstream teams?
- Which fields/files are required and which are incidental?
- What makes the run complete from the business user's point of view?
- What must never happen twice, such as duplicate export or duplicate submit?
- Which errors require manual intervention instead of retry?

## Output Model

Record each migrated task as:

- Inputs
- Steps
- Waiting conditions
- Outputs
- Validation rules
- Failure states
- Recovery or retry policy
