# 成本价导出迁移记录

## Business Goal

将影刀任务“成本价导出”迁移为纯 Python 财务任务包：从数据库汇总美团成本价数据，导出 Excel，并按配置交付到财务钉钉路线。

## Source Artifacts

- XBot package: local-only `packages/finance-processing/finance_automation/tasks/cost_price_export/source_materials/xbot_package`
- Original package reviewed from local source material; real package, production credentials, local paths, and group identifiers are not committed.

## Gold Standard SOP

| 顺序 | flow 文件 | 影刀节点 ID/名称 | 节点类型 | 页面/弹窗/iframe 状态 | 具体操作 | 点击目标 | 输入/选择内容 | 等待时间或等待条件 | 成功标志 | 异常/弹窗处理 | 引用 Python | Playwright 映射 | 是否允许偏离 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `.dev/main.flow.json` | `process.invoke_module` 调用 `data.export_cost_data` | 模块调用 | 无页面，纯脚本 | 执行数据导出函数 | 无 | 无 | 函数同步返回 | 返回 Excel 文件路径 | 数据库连接失败、SQL 失败、Excel 写入失败时任务失败 | `data.py` | 不使用 Playwright，迁移为 `run_cost_price_export` 的数据库查询和 Excel 写入 | 否 |
| 2 | `data.py` | `export_cost_data` 日期计算 | Python 逻辑 | 无页面 | 计算 `run_date - 2 天` 作为截止日期，取截止日期当月 1 日作为开始日期 | 无 | 运行日期 | 同步计算 | 得到 `month_start` 和 `cutoff_date` | 日期规则如业务变更需先确认 | `data.py` | `calculate_cost_price_window` | 否 |
| 3 | `data.py` | `export_cost_data` SQL 查询 | Python 逻辑 | 无页面 | 查询 `profit_loss_analysis_all_channel`，按门店汇总订单量、总费用、三方配送费、配送服务费、佣金和商品成本 | 无 | 数据库配置、日期窗口 | 数据库查询完成 | DataFrame 返回 | 无数据时仍导出空表，数据库异常时失败 | `data.py` | `query_cost_price_data` 使用参数化 SQL | 否 |
| 4 | `data.py` | `export_cost_data` Excel 导出 | Python 逻辑 | 无页面 | 写入 `成本数据` sheet | 无 | 输出目录 | 文件写入完成 | 生成 `美团成本数据_<运行日期>.xlsx` | 输出目录不可写时失败 | `data.py` | `write_cost_price_workbook` | 否 |
| 5 | `.dev/main.flow.json` | `process.invoke_module` 调用 `send.send_file` | 模块调用 | 无页面 | 执行文件交付函数 | 无 | 无 | 函数同步返回 | 钉钉接口响应 | 钉钉 token、上传、发送失败时任务失败 | `send.py` | `--deliver` 时执行钉钉交付 | 否 |
| 6 | `send.py` | `upload` | Python 逻辑 | 无页面 | 获取 token 后上传 Excel 文件 | 无 | 钉钉 App 配置、Excel 文件 | 上传接口返回 | 得到 `media_id` | token 或上传失败时失败 | `send.py` | `upload_dingtalk_file` 使用生成文件路径 | 是，修复原脚本硬编码文件路径 |
| 7 | `send.py` | `send_file` | Python 逻辑 | 无页面 | 发送钉钉群文件消息 | 无 | `robot_code + open_conversation_id` | 发送接口返回 | 钉钉接口响应 | 群或机器人配置错误时失败 | `send.py` | `send_dingtalk_file` 使用环境配置 | 是，生产敏感值不进入 GitHub |

## Migration Decisions

- 该任务不需要 Playwright，也不需要 Chrome/CDP。
- 影刀只承担流程编排，迁移后由一个 Python runner 顺序执行导出和可选交付。
- 原脚本的数据库、钉钉和本机路径硬编码不进入 GitHub；仓库保留环境变量 key、非敏感 delivery route id 和业务说明。
- 原脚本 `send.py` 硬编码上传文件路径，迁移时改为上传本次真实生成的 Excel 文件。
- 钉钉交付统一使用企业机器人 `robot_code + open_conversation_id` 路线。

## Required Local Environment Keys

推荐使用任务级本地配置文件：

- committed example: `packages/finance-processing/finance_automation/tasks/cost_price_export/config.example.json`
- local secret config: `packages/finance-processing/finance_automation/tasks/cost_price_export/config.local.json`

`config.local.json` 可以保存当前测试环境或生产环境的数据库、钉钉路线信息，但不提交 GitHub。

平台 Worker 也可以使用环境变量：

- `SPANAI_COST_PRICE_DB_HOST`
- `SPANAI_COST_PRICE_DB_PORT`
- `SPANAI_COST_PRICE_DB_USER`
- `SPANAI_COST_PRICE_DB_PASSWORD`
- `SPANAI_COST_PRICE_DB_NAME`
- `SPANAI_COST_PRICE_DB_CHARSET`
- `SPANAI_FINANCE_OUTPUT_DIR`
- `SPANAI_COST_PRICE_DINGTALK_APP_KEY`
- `SPANAI_COST_PRICE_DINGTALK_APP_SECRET`
- `SPANAI_COST_PRICE_DINGTALK_ROBOT_CODE`
- `SPANAI_COST_PRICE_DINGTALK_OPEN_CONVERSATION_ID`

## Validation Plan

- Unit tests cover date-window calculation, SQL business filters, workbook generation, and DingTalk upload using generated file path.
- Real run requires test database and test DingTalk route configured locally.

## Validation Evidence

- `2026-06-03`: Local real run generated `美团成本数据_2026-06-03.xlsx` with 45 rows.
- `2026-06-03`: DingTalk enterprise robot route using `robot_code + open_conversation_id` returned a process query key and pushed the file to the test group.

## Strict Production Gaps

- The task registry is still `manual`; production cadence and exact schedule time have not been enabled.
- Production database and production DingTalk route must be configured through ignored local/Worker config before production use.
- Final production test still needs to verify generated file row count, DingTalk delivery receipt, and finance recipient acceptance.
