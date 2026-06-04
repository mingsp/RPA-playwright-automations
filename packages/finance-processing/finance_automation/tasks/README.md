# Finance Tasks

Each finance automation task gets its own directory here.

Current and planned task directories:

- `weekly_export`: existing weekly billing export task registered as `finance-weekly-export`.
- `taobao_eleme_invoice`: planned Taobao/Eleme finance invoice migration.
- `delivery_fee_export`: pure Python delivery fee export task registered as `finance-delivery-fee-export`.
- `cost_price_export`: pure Python cost price export task registered as `finance-cost-price-export`.
- `profit_loss_by_channel_ingest`: pure script QNH profit loss by-channel database ingest task registered as `finance-profit-loss-by-channel-ingest`.
- `profit_loss_all_channel_ingest`: pure script QNH profit loss all-channel database ingest task registered as `finance-profit-loss-all-channel-ingest`.

New finance tasks should not be added to the package root. Put task-specific browser flow, processors, and platform logic under `tasks/<task_name>/`, then expose a command entrypoint under `scripts/run_<task_name>.py`.
