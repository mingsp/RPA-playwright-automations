---
name: rpa-migration-task-template
description: Template for creating one task-specific skill package after a Yingdao/XBot to Playwright migration is completed.
---

# RPA Migration Task Skill Template

Copy this structure when closing a completed migration. Keep the task skill short and reusable.

## Task Shape

- Domain:
- Business id:
- Task directory:
- Registry:
- Source of truth:
- Pattern:

## Gold-Standard Business Rules

- Record only business facts proven by XBot flow, referenced Python, or validated user confirmation.
- Include date/window rules, account/store scope, required filters, delivery route, and skip/submit rules.
- Mark source-package secrets as forbidden to reuse.

## Playwright Mapping

- Summarize the stable implementation pattern.
- Name critical waits, request guards, file checks, popup handling, and idempotency guards.
- Keep page selectors out unless they are uniquely important and stable.

## Reusable Pitfalls

- List pitfalls future migrations should check before browser work.
- Link the pitfall to the prevention rule, not only the symptom.

## Production Gaps To Check

- Can go production now: yes/no, with one sentence explaining why.
- Production config to replace:
  - account/login state:
  - delivery target:
  - date/window or schedule:
  - local env variables:
  - platform registry/enabled flag:
- List any gap between local validation and strict unattended production.
- Include platform integration, login state, delivery, resource locks, and first production run requirements.

## Validation Evidence Expected

- Unit tests:
- Real browser run:
- Platform run:
- Delivery/output proof:
- Secret scan:
