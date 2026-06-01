# Finance Common

Shared finance helpers belong here only after at least two finance tasks need the same behavior.

Current weekly-export helpers still live at the package root for backward compatibility. New migrations should put task-specific logic under `finance_automation/tasks/<task_name>/` first, then promote proven shared code into this directory.
