# Delivery Fee Export

`finance-delivery-fee-export` 迁移自影刀任务“配送费导出”。原影刀流程只做流程编排，核心业务在 Python 脚本中完成：

1. 从 MySQL 查询美团配送费数据。
2. 汇总门店配送订单数和基础配送费。
3. 导出 `美团配送数据_<运行日期>.xlsx`。
4. 可选推送到钉钉文件消息路线。

## Business Rule

当前按影刀脚本迁移的日期窗口是：

- `run_date`: 脚本运行日期。
- `cutoff_date`: `run_date - 2 天`。
- `month_start`: `cutoff_date` 所在月份的 1 号。

查询范围是 `month_start <= date <= cutoff_date`，并且 `channel = '全渠道'`。

## Local Configuration

每个任务维护自己的配置文件。

- `config.example.json`: 提交到 GitHub，用于说明本任务需要哪些配置。
- `config.local.json`: 本机真实配置，不提交 GitHub。

默认运行时会优先读取当前目录的 `config.local.json`。也可以使用 `--config` 指定其他配置文件。

配置文件方式：

```powershell
Copy-Item .\finance_automation\tasks\delivery_fee_export\config.example.json .\finance_automation\tasks\delivery_fee_export\config.local.json
```

然后把 `config.local.json` 中的数据库和钉钉测试配置改成本机真实值。

命令行运行时，是否推送由 `--deliver` 显式控制：不加 `--deliver` 只导出本地文件；加 `--deliver` 才上传并推送到配置的钉钉路线。

钉钉文件交付使用 `robot_code + open_conversation_id` 企业机器人路线。`AppKey/AppSecret/RobotCode/openConversationId` 必须属于同一个企业内部应用和目标群绑定。

环境变量方式仍然保留，适合平台 Worker 或临时命令行运行。真实配置只放本机环境变量、本地配置文件或平台 Worker 配置，不提交 GitHub。

```powershell
$env:SPANAI_DELIVERY_FEE_DB_HOST = "<db-host>"
$env:SPANAI_DELIVERY_FEE_DB_PORT = "3306"
$env:SPANAI_DELIVERY_FEE_DB_USER = "<db-user>"
$env:SPANAI_DELIVERY_FEE_DB_PASSWORD = "<db-password>"
$env:SPANAI_DELIVERY_FEE_DB_NAME = "<db-name>"
$env:SPANAI_DELIVERY_FEE_DB_CHARSET = "utf8mb4"
$env:SPANAI_FINANCE_OUTPUT_DIR = "<local-output-root>"
```

如果需要推送钉钉，再配置：

```powershell
$env:SPANAI_DELIVERY_FEE_DINGTALK_APP_KEY = "<app-key>"
$env:SPANAI_DELIVERY_FEE_DINGTALK_APP_SECRET = "<app-secret>"
$env:SPANAI_DELIVERY_FEE_DINGTALK_ROBOT_CODE = "<robot-code>"
$env:SPANAI_DELIVERY_FEE_DINGTALK_OPEN_CONVERSATION_ID = "<open-conversation-id>"
```

## Run

只导出本地文件：

```powershell
conda activate qnh-playwright
python .\scripts\run_delivery_fee_export.py
```

导出并推送到已配置的钉钉路线：

```powershell
python .\scripts\run_delivery_fee_export.py --deliver
```

指定运行日期做受控测试：

```powershell
python .\scripts\run_delivery_fee_export.py --run-date 2026-06-03
```

指定配置文件：

```powershell
python .\scripts\run_delivery_fee_export.py --config .\finance_automation\tasks\delivery_fee_export\config.local.json --deliver
```

## XBot Gold Standard

| 顺序 | 来源 | 操作 | 迁移结果 |
| --- | --- | --- | --- |
| 1 | `main.flow.json` | 调用 `data.export_delivery_data()` | `run_delivery_fee_export` 查询数据库并写 Excel |
| 2 | `main.flow.json` | 调用 `send.send_file()` | `--deliver` 时调用钉钉交付模块 |

影刀包中的生产数据库、钉钉密钥、群 ID 和本机路径只作为流程证据，不进入 GitHub。

## Production Readiness

当前结论：代码迁移已完成，本地真实导出和测试钉钉路线已验证；仓库默认配置不能直接上线生产。

上线生产前必须完成：

1. 在生产 Worker 上创建本任务的 `config.local.json` 或等价 Worker 配置。
2. 替换生产数据库配置：`host`、`port`、`user`、`password`、`database`、`charset`。
3. 如需推送群文件，替换生产钉钉路线配置：`app_key`、`app_secret`、`robot_code`、`open_conversation_id`，并在生产命令中启用 `--deliver`。
4. 配置生产输出目录和文件留存策略，确认生成的 Excel 会被平台归档或清理。
5. 当前 registry 仍是 `enabled: false` + `schedule.type: manual`；上线前需要改为正式调度、指定 Worker、确认重试和告警路线。
6. 做一次生产前验收：核对导出行数、Excel 字段、钉钉文件接收情况和财务接收人确认。

## Reuse Notes

- Task skill: `skills/task-skills/finance-delivery-fee-export/SKILL.md`
- Migration record: `docs/tasks/finance/settlement/finance-delivery-fee-export-migration.md`
- Production readiness summary: `docs/tasks/finance/settlement/finance-pure-script-production-readiness.md`
- 当前 registry 仍为手动任务；正式生产定时、生产库配置和生产钉钉交付还需要后续对齐。
