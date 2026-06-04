# Profit Loss By Channel Ingest

`finance-profit-loss-by-channel-ingest` 迁移自影刀任务“牵牛花_盈亏分析分渠道数据_入库”。

## Business Rule

- 从 cookie 数据库读取牵牛花 `_et` cookie，也支持配置文件直接提供 `_et`。
- 获取有权限的门店列表。
- 默认每天处理最近 33 天，顺序从远到近。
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

不带参数时会按影刀金标准处理最近 33 天。指定单日只用于修复或本地冒烟测试：

```powershell
python .\scripts\run_profit_loss_by_channel_ingest.py --target-date 2026-06-02
```

真实配置放在 `config.local.json`，不提交 GitHub。

## Reuse Notes

- Task skill: `skills/task-skills/finance-profit-loss-by-channel-ingest/SKILL.md`
- Migration record: `docs/tasks/finance/settlement/finance-profit-loss-by-channel-ingest-migration.md`
- 当前已完成本地测试库 33 天生产窗口重跑；正式生产库写入、调度启用、告警和下游验收仍需后续对齐。
