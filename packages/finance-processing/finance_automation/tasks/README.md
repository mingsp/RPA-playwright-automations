# Finance Tasks

Each finance automation task gets its own directory here.

Current and planned task directories:

- `weekly_export`: existing weekly billing export task registered as `finance-weekly-export`.
- `taobao_eleme_invoice`: planned Taobao/Eleme finance invoice migration.

New finance tasks should not be added to the package root. Put task-specific browser flow, processors, and platform logic under `tasks/<task_name>/`, then expose a command entrypoint under `scripts/run_<task_name>.py`.
