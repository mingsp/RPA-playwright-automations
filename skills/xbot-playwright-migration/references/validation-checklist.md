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
- Platform-managed tasks are triggered from the platform UI/API once before acceptance.
- For two-layer runs, a Worker claims the job and uploads logs, manifest, and artifacts.

## 4. Business Checks

- Date/window rule matches the clarified business requirement.
- Store/account/platform scope is correct.
- Required sheets/fields/files are present.
- Row counts or totals are plausible for the chosen scope.
- Duplicate submit/export risks are handled.
- The platform directory, folder, task name, schedule, and delivery route make sense to a business operator.

## 5. Platform Checks

- Registry entry appears in the correct business directory.
- Task-level delivery route id is configured without secrets.
- Resource locks are defined for shared Chrome profiles, accounts, outputs, and delivery bottlenecks.
- Run history status matches real outcome.
- UI does not show "pending configuration" when a local-worker delivery route is configured.
- Business-facing screens do not expose selectors, local paths, secrets, CDP ports, or low-level implementation constraints.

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
