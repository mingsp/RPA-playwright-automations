# 影刀迁移项目交付标准

本文定义开发同事完成一个影刀业务迁移后，最终应该交付给平台负责人的“完整迁移项目”。只有交付物统一，后续才能稳定接入服务器控制台和自动化平台。

## 1. 交付边界

开发同事负责：

- 读懂影刀完整包和业务流程。
- 完成 Playwright 脚本迁移。
- 在自己的本地执行电脑上跑通真实业务流程。
- 产出可验证的文件、数据或交付结果。
- 写好测试、业务迁移文档、问题和解决方案沉淀。
- 提供平台接入建议。

平台负责人负责：

- 把已验收的脚本放入自动化平台。
- 配置服务器控制台。
- 配置 Worker、任务目录、调度、交付路由。
- 做平台运行验收。

开发同事不直接改造 `RPA-automation-platform`，除非平台负责人明确授权。

## 2. 标准目录

一个完整业务应放在对应业务域下，并保持隔离：

```text
packages/<domain>-processing/
  <domain>_automation/
    common/
    tasks/
      <task_name>/
        __init__.py
        runner.py
        platforms/
        processors/
  scripts/
    run_<task_name>.py
  tests/
    <task_name>/
      test_<business_rule>.py
  README.md

docs/
  tasks/
    <domain>/
      <folder>/
        <task_id>-migration.md

registry/
  <domain>/
    <folder>/
      <task_id>.yaml
```

说明：

- `<domain>` 使用 `finance`、`realtime`、`t1` 等业务域。
- `<folder>` 使用平台业务目录，例如 `weekly-billing`、`invoice`、`store-sales`。
- `<task_name>` 使用 Python 友好的英文短名，例如 `taobao_eleme_invoice`、`store_sales`、`daily_report`。
- `<task_id>` 使用平台和 GitHub 友好的短横线，例如 `finance-taobao-eleme-invoice`。
- 公共能力放 `common`，当前任务独有逻辑放 `tasks/<task_name>`。
- 不允许把多个完整业务混在一个脚本里。

## 3. 必须交付的文件

| 类型 | 要求 |
| --- | --- |
| 脚本入口 | `scripts/run_<task_name>.py`，能在本地命令行运行。 |
| 业务实现 | 放在当前业务任务目录，不污染其他任务。 |
| 文件/API/数据处理 | 有独立函数或模块，不能全部堆在页面点击代码里。 |
| manifest | 记录本次运行的平台、范围、文件、校验、错误或交付结果。 |
| 测试 | 至少覆盖日期/范围、导出记录匹配、文件处理、关键幂等逻辑。 |
| 业务迁移文档 | 记录影刀金标准、迁移设计、本地验收、问题和解决方案。 |
| 任务级 Skill | `skills/task-skills/<task_id>/SKILL.md`，记录该任务的复用入口、金标准、踩坑和验收规则。 |
| 平台接入建议 | 非敏感 registry 草案、资源锁、交付路由类型、环境变量 key。 |

## 4. 业务迁移文档固定结构

每个业务都要新增一份迁移文档：

```text
docs/tasks/<domain>/<folder>/<task_id>-migration.md
```

内容结构：

```text
# <业务名称>影刀迁移说明

## 1. 业务目标
## 2. 影刀来源材料
## 3. 影刀金标准流程
## 4. Playwright 迁移设计
## 5. 输入、输出和交付
## 6. 本地运行方式
## 7. 本地真实验收结果
## 8. 问题和解决方案
## 9. 平台接入建议
## 10. 剩余风险
```

文档中不能写：

- 本机磁盘路径。
- 商家账号、密码、Cookie。
- 钉钉密钥、群 ID、Webhook、Token。
- Worker Token。
- 真实下载文件内容。

## 4.1 任务级 Skill 固定结构

每完成一个完整任务，都要新增或更新任务级 Skill：

```text
skills/task-skills/<task_id>/SKILL.md
```

内容要简洁，但必须写清楚：

- 什么时候使用这个任务 Skill。
- 影刀金标准中不能偏离的业务事实。
- 代码入口、任务目录、测试入口和非敏感 registry 名称。
- 已验证的本地验收结果。
- 已踩过的坑和可复用解决方案。
- 严格生产标准下还未完成的缺口。

任务级 Skill 不能写真实账号、Cookie、数据库密码、钉钉密钥、群 ID、本机路径或真实文件内容。每累计 3-5 个任务级 Skill，平台负责人要做一次总 Skill 汇总，把通用模式提炼回 `skills/xbot-playwright-migration`。

## 5. 平台接入建议格式

开发同事不直接改平台，但要提供接入建议：

```yaml
id: <task-id>
name: <业务显示名称>
category: <finance|realtime|t1|operations|reports>
folder: <business-folder>
description: <业务输出说明>
owner: <业务负责人或自动化负责人>
enabled: false
schedule:
  type: manual
runtime:
  type: conda
  env: qnh-playwright
working_directory: packages/<domain>-processing
command:
  - python
  - scripts/run_<task_name>.py
outputs:
  artifact_root: packages/<domain>-processing/outputs
resources:
  - chrome-profile:<profile-alias>
  - account:<platform-or-business-account-alias>
  - output:<task-output-alias>
delivery:
  route_type: dingtalk|database|local|api|none
  route_id: <non-secret-route-id>
```

注意：

- 这是接入建议，不要求开发同事提交到 `registry`。
- `route_id` 是非敏感路由名，不是真实群 ID。
- `enabled` 默认建议为 `false`，平台负责人验收后再启用。

## 6. 本地验收标准

交付前必须本地验证：

- 已使用本地登录态打开真实业务页面。
- 页面动作与影刀金标准一致。
- 没有错误日期、错误门店、错误账号、错误平台范围。
- 远端导出不会重复提交。
- 下载文件完整、可打开、可校验。
- API 数据有字段校验和去重逻辑。
- 输出 manifest 可读。
- 测试通过。
- 长期问题库已更新，或业务迁移文档注明本次没有新增通用坑。

## 7. 交付给平台负责人的清单

最终交付时，同事需要给平台负责人：

- 业务迁移分支名。
- 本地运行命令。
- 本地测试命令和结果。
- 本地真实验收结果。
- 输出样例说明，不提交真实敏感文件。
- 业务迁移文档路径。
- 任务级 Skill 路径。
- 长期问题库更新说明。
- 平台接入建议。
- 需要平台负责人配置的环境变量 key。
- 是否存在未解决风险。

## 8. 给 Codex 的约束指令

开发同事可以在实现前把这段发给 Codex：

```text
请按 docs/migration-deliverable-standard.md 约束本次影刀迁移交付。

要求：
1. 我只负责本地 Playwright 迁移和本地真实验收，不直接改造 automation-platform。
2. 不要在代码或文档中写本机磁盘路径、真实账号、密钥、群 ID、Token、Webhook。
3. 同一个完整业务必须放在独立任务目录。
4. 最终必须提供本地运行入口、测试、manifest、业务迁移文档、长期问题库更新和平台接入建议。
5. 每个完整任务必须维护任务级 Skill，路径为 skills/task-skills/<task_id>/SKILL.md。
6. 如果需要平台接入，只输出非敏感 registry 草案和资源锁建议，交给平台负责人处理。
```
