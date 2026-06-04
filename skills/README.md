# SpanAI Skills

This directory contains Codex skills maintained for SpanAI automation migration work.

## Current Skill Package

The current migration skill package is:

```text
skills/xbot-playwright-migration/
```

It contains:

- `SKILL.md`: main trigger, workflow, and routing rules.
- `references/`: layered reference documents for preflight, XBot flow analysis, implementation, pitfalls, handoff, validation, and prompts.

Task-level skills live in:

```text
skills/task-skills/
```

They capture the reusable details of one completed migration task. Use them after loading the main migration skill when a new task resembles an existing task.

## Who Uses It

Migration developers use `xbot-playwright-migration` to:

- analyze Yingdao/XBot packages;
- migrate one business workflow to Playwright;
- validate the task locally;
- prepare a clean handoff package for the platform owner;
- record reusable pitfalls and fixes.

Platform owners may also use the skill when integrating a completed migration into the automation platform.

## Install Concept

For Codex to discover the skill, the `xbot-playwright-migration` folder should be copied into the user's local Codex skills directory according to that user's own machine setup.

Do not hard-code one developer's local path in this repository.

## Supporting Docs

Before a coworker starts a new migration, read:

- `docs/development-preparation.md`: environment, Python, Chrome login state, source materials, local config, and Skill setup.
- `docs/repository-architecture.md`: repository domain, task, registry, and migration-doc layout rules.
- `docs/coworker-development-mechanism.md`: end-to-end coworker workflow from XBot package analysis to platform-owner handoff.
- `docs/migration-skill-package-collection.md`: which Skill to use at each migration stage.
- `docs/migration-deliverable-standard.md`: final handoff standard for a completed local migration project.
- `docs/rpa-migration-pitfalls-and-solutions.md`: long-term pitfall and solution ledger.

## Task Skill Accumulation

Each completed migration should add or update a task skill under:

```text
skills/task-skills/<task-id>/SKILL.md
```

Task skills should stay concise and reusable. Include the task shape, gold-standard XBot facts, Playwright mapping, production gaps, and pitfalls that future migrations should check before browser work.

Every completed task must explicitly answer:

- whether it can go to production now;
- which test/local values must be replaced with production config;
- which env variables, accounts, browser profiles, delivery targets, registry flags, and resource locks must be confirmed;
- which strict production gaps remain.

Use an existing task skill as the template when closing a new task, and keep the main `xbot-playwright-migration` skill focused on shared migration rules.
