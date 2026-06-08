# 牵牛花历史缺勤导出入库影刀迁移说明

## 1. 业务目标

按影刀任务“牵牛花_导出历史缺勤数据-范围版_下载入库”的金标准流程，导出牵牛花历史缺勤范围版数据，下载 Excel，校验门店名，并写入历史缺勤周期数据表。

## 2. 影刀来源材料

- 主流程：`main.flow.json`
- 代码流程：`export_data.py`、`download.py`、`write_database.py`
- 视频：本任务确认不需要视频辅助

真实影刀包放在任务目录 `source_materials/xbot_package/` 的本地忽略区，不提交 GitHub。

## 3. 影刀金标准流程

1. 通过 `qnh-et-token` 技能读取牵牛花 `_et` cookie。
2. 调用 `export_data.main`。
3. 固定等待 60 秒。
4. 调用 `download.main`。
5. 固定等待 2 秒。
6. 再次调用 `export_data.main`。
7. 固定等待 60 秒。
8. 再次调用 `download.main`。

固定等待必须保持；第二轮是补偿执行，不删除。

## 4. Playwright 迁移设计

本任务实际为 API + 文件 + 数据库混合任务，不需要页面点击。迁移代码位于：

```text
packages/t1-processing/t1_automation/tasks/qnh_absence_history_export/
```

主要模块：

- `repository.py`：查询/写入状态表。
- `token_provider.py`：调用 `qnh-et-token` 技能读取 `_et`。
- `api.py`：牵牛花门店、导出、任务中心、下载接口。
- `matching.py`：任务名和导出时间窗口匹配。
- `processor.py`：Excel 校验、清洗、去重、入库。
- `runner.py`：严格编排两轮影刀流程。

## 5. 输入、输出和交付

- 输入：数据库中最新牵牛花 cookie、门店权限接口、当前日期。
- 日期规则：每月 1 日取上月整月；其他日期取 T-7 到 T-1。
- 输出：下载到 `QNH_ABSENCE_DOWNLOAD_DIR` 指定目录的 Excel 文件，以及数据库写入结果。
- 幂等：已入库成功的门店和日期范围跳过；目标数据表使用唯一索引和 `INSERT IGNORE`。

## 6. 本地运行方式

```powershell
cd packages/t1-processing
python scripts/run_qnh_absence_history_export.py --manifest outputs/qnh_absence_history_export/manifest.json
```

## 7. 本地真实验收结果

实现阶段未执行真实任务，因为该命令会提交真实导出并写数据库。

已完成静态和单元验证：

```powershell
python -m pytest -q tests/qnh_absence_history_export
python -m compileall -q t1_automation scripts
```

结果：7 个测试通过，语法编译通过。

## 8. 问题和解决方案

- 命中历史坑：异步导出可能重复提交。处理方式：保留影刀两轮补偿，但每次导出前查询状态表，已入库成功则跳过。
- 命中历史坑：下载任务可能匹配错误。处理方式：按任务名日期范围和导出前后时间窗口匹配。
- 命中历史坑：Excel 内容可能不属于目标门店。处理方式：读取第 3 行 I 列校验门店名。

本次没有新增通用坑。

## 9. 平台接入建议

```yaml
id: t1-qnh-absence-history-export
name: 牵牛花历史缺勤导出入库
category: t1
folder: attendance
enabled: false
schedule:
  type: manual
runtime:
  type: python
working_directory: packages/t1-processing
command:
  - python
  - scripts/run_qnh_absence_history_export.py
outputs:
  artifact_root: packages/t1-processing/outputs
resources:
  - database:qnh-data
  - output:qnh-absence-history
retry:
  max_attempts: 1
  retry_interval_seconds: 300
```

需要本地配置的环境变量 key：

```text
QNH_ET_DB_HOST
QNH_ET_DB_USER
QNH_ET_DB_PASSWORD
QNH_ET_DB_NAME
QNH_ABSENCE_DB_HOST
QNH_ABSENCE_DB_USER
QNH_ABSENCE_DB_PASSWORD
QNH_ABSENCE_DB_NAME
QNH_ABSENCE_DOWNLOAD_DIR
QNH_MTGSIG_URL
```

## 10. 剩余风险

- 真实运行会提交牵牛花导出任务并写数据库，需要在业务允许窗口执行。
- 如果牵牛花任务中心任务名格式变化，需更新 `matching.py` 的任务名匹配测试。
