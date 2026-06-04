# 牵牛花_盈亏分析分渠道数据_入库迁移记录

## Business Goal

将影刀任务“牵牛花_盈亏分析分渠道数据_入库”迁移为纯脚本财务入库任务：从牵牛花 API 获取分渠道盈亏分析数据，幂等写入 `profit_loss_analysis_by_channel`。

## Source Artifacts

- XBot package: local-only `packages/finance-processing/finance_automation/tasks/profit_loss_by_channel_ingest/source_materials/xbot_package`
- Original package reviewed from local source material; cookies, database credentials, mtgsig service address, local paths, and account information are not committed.

## Gold Standard SOP

| 顺序 | flow 文件 | 影刀节点 ID/名称 | 节点类型 | 状态 | 具体操作 | 输入/选择内容 | 等待条件 | 成功标志 | 异常处理 | 引用 Python | 迁移映射 | 是否允许偏离 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `.dev/main.flow.json` | `xbot_extensions.activity_ef8424a1.main` 读取牵牛花 cookies | 扩展调用 | 无页面脚本 | 获取 `_et` cookie | cookie 数据库最新记录 | 同步返回 | 得到 token | cookie 不存在则失败 | `xbot_robot(5)/get_cookies.py` | `cookie_store` 查询最新 cookies 并提取 `_et`，也支持 `qnh_api.et` | 是，改为配置化 cookie 数据库来源 |
| 2 | `.dev/main.flow.json` | `process.invoke_module` 调用 `write_database.main` | 模块调用 | 无页面脚本 | 传入 token 执行入库 | `_et` | 函数返回 | 写入完成 | API/数据库失败时任务失败 | `write_database.py` | `run_profit_loss_ingest` | 否 |
| 3 | `write_database.py` | `get_poi_info` | Python 逻辑 | 无页面 | 获取门店列表 | `_et`、mtgsig | 接口返回 | poiId 列表 | 无门店则失败 | `write_database.py` | `get_poi_ids` | 否 |
| 4 | `write_database.py` | `create_table_if_needed` | Python 逻辑 | 无页面 | 创建/检查目标表 | `profit_loss_analysis_by_channel` | SQL 执行完成 | 表存在 | 建表失败时失败 | `write_database.py` | `create_table_if_needed` | 否 |
| 5 | `write_database.py` | `delete_old_data` | Python 逻辑 | 无页面 | 清理 6 个月前旧数据 | retention months | SQL 执行完成 | 旧数据清理完成 | 删除失败时失败 | `write_database.py` | `delete_old_data` | 否 |
| 6 | `write_database.py` | 日期和门店类别循环 | Python 逻辑 | 无页面 | 默认处理最近 33 天，门店类别为总部和加盟商 | 日期、poitype | 每个 scope 完成 | scope 结果记录 | 单 scope 失败任务失败 | `write_database.py` | `calculate_date_range` + scope loop | 否 |
| 7 | `write_database.py` | `get_profit_loss_data` | Python 逻辑 | 无页面 | 分页获取分渠道盈亏数据 | viewCode、poiIds、channelIds | pageInfo 无更多页 | 数据列表 | API 失败时失败 | `write_database.py` | `fetch_profit_loss_rows` | 否 |
| 8 | `write_database.py` | 删除后插入 | Python 逻辑 | 无页面 | 按日期和门店类别替换写入 | `date + poitype` | 事务提交 | 不重复入库 | 失败时回滚 | `write_database.py` | `replace_scope_data` | 是，改为先拉取成功再事务替换 |

## Idempotency Decision

影刀原脚本先删除当前日期和门店类别，再插入接口数据。迁移后保留“按范围替换”的业务口径，但将删除和插入放到同一事务，并且先拉取数据成功后再删除旧数据。这样每天重复运行不会产生重复数据，接口失败时也不会清空已有数据。

## Local Test Database

本地测试库使用 `spanai_qnh_test`，表结构与生产目标表一致。上线时只替换 `config.local.json` 的数据库连接信息。

## Validation Plan

- Unit tests cover date range, field mapping, table SQL, config loading, and API failure handling.
- Real validation requires local test MySQL plus cookie database access.

## Validation Evidence

- `2026-06-04`: Created local test database `spanai_qnh_test` and verified target table schemas.
- `2026-06-04`: Read latest QNH `_et` from the configured cookie database.
- `2026-06-04`: Real API ingest for `2026-06-02` fetched and inserted 134 rows.
- `2026-06-04`: Re-ran the same date; database row count remained 134, proving idempotent replacement.
- `2026-06-04`: Production-window test against local test database covered 33 dates from `2026-05-02` to `2026-06-03`; task succeeded with 4,287 fetched/inserted rows and 0 failed scopes.
- `2026-06-04`: Short smoke-test request delay caused QNH `403 Forbidden` during a 33-day run. Restored the XBot-style date delay and added a guard that rejects standard-window runs with date delay below 3 seconds.

## Strict Production Gaps

- The 33-day production-window run has only been verified against a local test database, not the production database.
- Production database host, account, retention policy, backup/rollback plan, and table permissions still need platform-owner confirmation.
- The registry entry is still disabled; exact daily schedule time, Worker assignment, retry policy, and alert route still need production approval.
- Production row-count acceptance thresholds and downstream consumer checks are not yet signed off by finance/data owners.
- Final production test should run once with production-like config, then compare manifest totals, database counts, and downstream query results before enabling the schedule.
