# Validation Checklist

Run this before saying a migration is complete.

## Code Checks

- Unit tests cover fragile selectors, date/window rules, idempotency, and file transforms.
- Existing package tests pass.
- No unrelated refactors are mixed into the migration.

## Real-Run Checks

- Browser uses the intended logged-in profile or approved session setup.
- The run reaches the real platform pages.
- Outputs are new or deliberately adopted from a valid same-scope task.
- Files are complete and readable.
- API-captured data matches expected fields and row counts.
- Delivery target receives the expected files/messages when delivery is in scope.
- Platform-managed tasks are triggered from the platform UI/API once before acceptance.

## Business Checks

- Date/window rule matches the clarified business requirement.
- Store/account/platform scope is correct.
- Required sheets/fields/files are present.
- Row counts or totals are plausible for the chosen scope.
- Duplicate submit/export risks are handled.
- The platform directory, folder, task name, schedule, and delivery route make sense to a business operator.

## Repository Checks

- Do not commit local disk paths, account names, tokens, chat IDs, screenshots with secrets, or flow secrets.
- Use placeholders and environment variables in docs.
- Confirm Git identity matches the allowed account.
- Push only after tests and secret scan.
