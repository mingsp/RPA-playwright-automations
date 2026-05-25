# SpanAI Playwright Automations Context

## Domain Language

- **Automation Package:** A runnable business script package under `packages/`.
- **Finance Weekly Export:** The current finance workflow that exports Taobao Flash, JD Seconds, and Douyin Laike files for the previous Monday-to-Sunday business window.
- **Submit Phase:** The browser interaction phase that starts an export task and captures enough record identity to poll later.
- **Collect Phase:** The polling/download/validation phase that turns a submitted export task into a final local artifact.
- **Business Date Range:** The required data window. For weekly finance exports this is always previous Monday through Sunday.
- **Final File:** The local file that finance reviews. Taobao keeps five required sheets; JD extracts one Excel from zip; Douyin keeps the downloaded workbook.
- **Manifest:** The JSON contract consumed by `automation-platform`.

## Product Principles

- Trigger all platform exports first, then poll and download.
- Validate business dates from business columns, not misleading timestamps.
- Prefer backend export records and signed file URLs over brittle DOM download waits.
- Keep browser login state local and reusable through Chrome/CDP.
- Keep old `export_*` functions as compatibility wrappers around the submit/collect model.

## Repository Boundaries

- This repo owns business automation scripts and registry YAML.
- `automation-platform` owns scheduling, queueing, operator UI, logs, and artifact browsing.
