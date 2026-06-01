# Validation Checklist

Run this before saying a migration is complete.

## 1. Pre-Implementation Checks

- Source artifacts are classified.
- XBot `.flow.json` and referenced Python are mapped when available.
- Business acceptance sentence is written.
- Date/window rule is testable.
- Store/account/platform scope is testable.
- Delivery target type is known.
- Duplicate submit/export risk has an idempotency rule.
- Sensitive values are planned for ignored config or environment variables only.

## 2. Code Checks

- Unit tests cover fragile selectors, date/window rules, idempotency, and file transforms.
- Existing package tests pass.
- No unrelated refactors are mixed into the migration.
- Request guards exist for high-risk submitted filters when the target page exposes request payloads.
- Download logic validates final file completeness and content.
- Manifest records platform, period/scope, artifacts, validation, and delivery result.

## 3. Real-Run Checks

- Browser uses the intended logged-in profile or approved session setup.
- The run reaches the real platform pages.
- Outputs are new or deliberately adopted from a valid same-scope task.
- Files are complete and readable.
- API-captured data matches expected fields and row counts.
- Delivery target receives the expected files/messages when delivery is in scope.
- Migration-developer acceptance requires a local command run that produces validated business output.
- Platform UI/API acceptance is required only when the user explicitly asks for platform-owner integration.
- For two-layer platform-owner runs, a Worker claims the job and uploads logs, manifest, and artifacts.

## 4. Business Checks

- Date/window rule matches the clarified business requirement.
- Store/account/platform scope is correct.
- Required sheets/fields/files are present.
- Row counts or totals are plausible for the chosen scope.
- Duplicate submit/export risks are handled.
- The platform handoff proposal contains directory, folder, task name, schedule, resource locks, and delivery route type for the platform owner.

## 5. Platform Handoff Checks

- A non-secret registry proposal is provided when the task will later enter the automation platform.
- Task-level delivery route type is described without secrets.
- Resource locks are proposed for shared Chrome profiles, accounts, outputs, and delivery bottlenecks.
- Required local environment keys are listed without values.
- Business-facing names and descriptions do not expose selectors, local paths, secrets, CDP ports, or low-level implementation constraints.
- Actual platform UI/API run checks are done by the platform owner after handoff.

## 6. Repository Checks

- Do not commit local disk paths, account names, tokens, chat IDs, screenshots with secrets, or flow secrets.
- Use placeholders and environment variables in docs.
- Confirm Git identity matches the allowed account.
- Push only after tests and secret scan.

## 7. Completion Evidence

Record:

- run id or timestamp;
- business window/scope;
- files/data produced;
- validation result;
- delivery result;
- tests run;
- unresolved risks, if any.
