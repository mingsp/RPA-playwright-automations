# SpanAI Playwright Automations Agent Guide

## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues for `SpanAI-Automation/playwright-automations`. See `docs/agents/issue-tracker.md`.

### Triage labels

Use the default mattpocock/skills triage vocabulary. See `docs/agents/triage-labels.md`.

### Domain docs

This repo uses a single-context domain model in `CONTEXT.md` with ADRs under `docs/adr/`. See `docs/agents/domain.md`.

## Engineering Rules

- Read `CONTEXT.md` before changing automation behavior.
- Use Playwright scripts only for business automation packages; platform orchestration belongs in `automation-platform`.
- Keep machine-specific paths in environment variables only.
- Add tests for business date rules, file processing, export record parsing, and manifest behavior.
