# 财务纯脚本任务上线状态总览

本文档记录已迁移的财务纯脚本任务是否完成、是否可以直接上线生产，以及上线前必须替换或补齐的配置。仓库不保存真实数据库密码、钉钉密钥、群 ID、本机路径或生产账号信息。

## Overall Status

| 任务 | 当前完成状态 | 是否可直接上线生产 | 已验证内容 | 上线前必须完成 |
| --- | --- | --- | --- | --- |
| 美团配送数据导出 | 已完成代码迁移和测试路线验证 | 否 | 本地真实导出 Excel；测试钉钉文件推送成功 | 生产数据库配置、生产钉钉路线、正式调度、Worker、重试告警、财务验收 |
| 美团成本价导出 | 已完成代码迁移和测试路线验证 | 否 | 本地真实导出 Excel；测试钉钉文件推送成功 | 生产数据库配置、生产钉钉路线、正式调度、Worker、重试告警、财务验收 |
| 牵牛花盈亏分析分渠道数据入库 | 已完成代码迁移和本地测试库 33 天窗口重跑 | 否 | 本地测试库幂等入库；33 天窗口成功；全量测试通过 | 生产数据库配置、牵牛花 API/cookie 来源、正式调度、Worker、重试告警、下游验收 |
| 牵牛花盈亏分析全渠道数据入库 | 已完成代码迁移和本地测试库 33 天窗口重跑 | 否 | 本地测试库幂等入库；33 天窗口成功；全量测试通过 | 生产数据库配置、牵牛花 API/cookie 来源、正式调度、Worker、重试告警、下游验收 |

结论：四个任务都已完成迁移开发和测试侧验证，但不能拿仓库默认配置直接上线生产。生产上线的动作是配置和运维交接，不应该把真实配置写入 GitHub。

## Delivery Fee Export

任务 ID：`finance-delivery-fee-export`

生产上线前需要：

1. 创建生产 Worker 的任务配置文件或平台配置。
2. 替换数据库连接：`host`、`port`、`user`、`password`、`database`、`charset`。
3. 替换钉钉企业机器人路线：`app_key`、`app_secret`、`robot_code`、`open_conversation_id`。
4. 确认生产命令是否启用 `--deliver`；如果要推送群文件，必须启用。
5. 将 registry 从手动禁用状态改为正式调度，并确认 Worker、重试和告警。
6. 完成一次生产前验收：Excel 行数、字段、文件名、钉钉接收和财务接收人确认。

## Cost Price Export

任务 ID：`finance-cost-price-export`

生产上线前需要：

1. 创建生产 Worker 的任务配置文件或平台配置。
2. 替换数据库连接：`host`、`port`、`user`、`password`、`database`、`charset`。
3. 替换钉钉企业机器人路线：`app_key`、`app_secret`、`robot_code`、`open_conversation_id`。
4. 确认生产命令是否启用 `--deliver`；如果要推送群文件，必须启用。
5. 将 registry 从手动禁用状态改为正式调度，并确认 Worker、重试和告警。
6. 完成一次生产前验收：Excel 行数、字段、文件名、钉钉接收和财务接收人确认。

## Profit Loss By Channel Ingest

任务 ID：`finance-profit-loss-by-channel-ingest`

生产上线前需要：

1. 创建生产 Worker 的任务配置文件或平台配置。
2. 替换目标数据库连接：`host`、`port`、`user`、`password`、`database`、`charset`。
3. 确认生产表权限、备份、回滚和数据保留策略。
4. 配置牵牛花访问来源：`mtgsig_url`，以及 `qnh_api.et` 或 `cookie_store` 数据库来源。
5. 保持标准运行窗口为最近 33 天；定时生产不要使用 `--target-date`。
6. 保持标准窗口运行的 `date_delay_seconds >= 3`，避免接口风控。
7. 将 registry 从禁用状态改为正式每日调度，并确认 Worker、重试和告警。
8. 完成一次生产前验收：manifest、数据库行数、下游查询和业务接收人确认。

## Profit Loss All Channel Ingest

任务 ID：`finance-profit-loss-all-channel-ingest`

生产上线前需要：

1. 创建生产 Worker 的任务配置文件或平台配置。
2. 替换目标数据库连接：`host`、`port`、`user`、`password`、`database`、`charset`。
3. 确认生产表权限、备份、回滚和数据保留策略。
4. 配置牵牛花访问来源：`mtgsig_url`，以及 `qnh_api.et` 或 `cookie_store` 数据库来源。
5. 保持标准运行窗口为最近 33 天；定时生产不要使用 `--target-date`。
6. 保持标准窗口运行的 `date_delay_seconds >= 3`，避免接口风控。
7. 将 registry 从禁用状态改为正式每日调度，并确认 Worker、重试和告警。
8. 完成一次生产前验收：manifest、数据库行数、下游查询和业务接收人确认。

## Update Rule

每完成一个新的纯脚本迁移任务，都要同步更新：

1. 任务 README 的 `Production Readiness`。
2. 任务级 Skill 的 `Production Gaps` 或 `Production Readiness Gate`。
3. 本总览文档的状态表。
4. 对应迁移记录中的验证证据和严格生产缺口。
