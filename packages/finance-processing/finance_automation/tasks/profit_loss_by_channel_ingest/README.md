# Profit Loss By Channel Ingest

`finance-profit-loss-by-channel-ingest` 迁移自影刀任务“牵牛花_盈亏分析分渠道数据_入库”。

## Business Rule

- 从 cookie 数据库读取牵牛花 `_et` cookie，也支持配置文件直接提供 `_et`。
- 获取有权限的门店列表。
- 默认处理截止到 T-2 的最近 33 天，顺序从远到近。例如 2026-06-05 运行时，最后一天是 2026-06-03。
- 每天分别处理“总部”和“加盟商”两个门店类别。
- 调用牵牛花分渠道盈亏分析接口，跳过“汇总”行。
- 写入 `profit_loss_analysis_by_channel`。

## Idempotency

本任务不能重复入库。迁移后的实现按 `date + poitype` 做事务级替换：

1. 先完整拉取当前日期和门店类别的数据。
2. 拉取成功后，在同一个事务内删除目标范围旧数据。
3. 插入本次新数据。
4. 失败时回滚，避免半截入库。

表级唯一键保留影刀原始口径：`store_name + channel_name + date`。

## Local Test Database

开发和验证时使用本机测试数据库，例如 `spanai_qnh_test`。上线时只改 `config.local.json` 里的数据库连接，不改代码。

## Run

```powershell
conda activate qnh-playwright
python .\scripts\run_profit_loss_by_channel_ingest.py
```

不带参数时会按影刀金标准处理截止到 T-2 的最近 33 天。指定单日只用于修复或本地冒烟测试：

```powershell
python .\scripts\run_profit_loss_by_channel_ingest.py --target-date 2026-06-02
```

真实配置放在 `config.local.json`，不提交 GitHub。

## Production Readiness

当前结论：代码迁移已完成，本地测试库已完成 33 天生产窗口重跑；仓库默认配置不能直接上线生产。

上线生产前必须完成：

1. 在生产 Worker 上创建本任务的 `config.local.json` 或等价 Worker 配置。
2. 替换目标生产数据库配置：`host`、`port`、`user`、`password`、`database`、`charset`，并确认目标表权限、备份、回滚和保留策略。
3. 配置牵牛花 API 访问来源：`mtgsig_url`，以及 `qnh_api.et` 或 `cookie_store` 数据库读取方式；生产环境不能依赖临时手动 token。
4. 保持标准运行窗口为截止 T-2 的最近 33 天，`date_delay_seconds` 不低于 3 秒；定时生产运行不要使用 `--target-date`。
5. 当前 registry 为手动运行，暂不启用每日定时；恢复定时前需要先补齐平台运行日志查看、指定 Worker、确认重试和告警路线。
6. 做一次生产前验收：对比运行 manifest、数据库行数、下游查询结果，并由财务或数据接收方确认。

## Reuse Notes

- Task skill: `skills/task-skills/finance-profit-loss-by-channel-ingest/SKILL.md`
- Migration record: `docs/tasks/finance/settlement/finance-profit-loss-by-channel-ingest-migration.md`
- Production readiness summary: `docs/tasks/finance/settlement/finance-pure-script-production-readiness.md`
- 当前已完成本地测试库 33 天生产窗口重跑；正式生产库写入、调度启用、告警和下游验收仍需后续对齐。标准窗口必须截止到 T-2，避免写入未沉淀完整的 T-1 数据。
