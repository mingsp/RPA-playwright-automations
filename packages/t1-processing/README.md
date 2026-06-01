# T-1 Processing

Reserved for T-1 business data Playwright jobs.

This package can contain multiple T-1 tasks under:

```text
t1_automation/tasks/<task_name>/
scripts/run_<task_name>.py
tests/<task_name>/
```

Finance processing must run end to end before T-1 jobs are implemented, but the directory boundary is reserved now so future T-1 tasks do not mix with finance or realtime code.
