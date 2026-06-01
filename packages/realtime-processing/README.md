# Realtime Processing

Reserved for realtime business data Playwright jobs.

This package can contain multiple realtime tasks under:

```text
realtime_automation/tasks/<task_name>/
scripts/run_<task_name>.py
tests/<task_name>/
```

Finance processing must run end to end before realtime jobs are implemented, but the directory boundary is reserved now so future realtime tasks do not mix with finance or T-1 code.
