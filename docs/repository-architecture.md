# RPA Playwright 自动化仓库架构

本文定义 `RPA-playwright-automations` 的长期目录和任务划分规则。后续财务、实时、T-1 以及更多影刀迁移任务，都必须按这套结构落地，避免把多个业务堆在同一个脚本或同一个目录里。

## 1. 分层模型

仓库按四层组织：

```text
业务域 domain
-> 业务目录 folder
-> 自动化任务 task
-> 平台注册 registry
```

### 1.1 业务域

业务域对应 `packages/<domain>-processing`：

| 业务域 | 包目录 | 说明 |
| --- | --- | --- |
| finance | `packages/finance-processing` | 财务类任务，例如周账单、开发票、对账、结算文件。 |
| realtime | `packages/realtime-processing` | 实时数据类任务，例如实时门店、订单、运营监控。 |
| t1 | `packages/t1-processing` | T-1 数据类任务，例如昨日数据、日报、复核报表。 |

业务域是代码依赖和测试依赖的边界。财务任务不要放到 realtime 包里，实时任务也不要为了复用代码放到 finance 包里。

### 1.2 业务目录

业务目录对应平台上的二级目录，也对应 registry 里的 `folder`。

建议保留的目录：

| 业务域 | folder | 中文含义 | 示例任务 |
| --- | --- | --- | --- |
| finance | `weekly-billing` | 周账单采集 | `finance-weekly-export` |
| finance | `invoice` | 发票相关 | `finance-taobao-eleme-invoice` |
| finance | `reconciliation` | 对账 | 后续对账任务 |
| finance | `settlement` | 结算 | 后续结算任务 |
| realtime | `store-sales` | 门店实时数据 | 后续实时门店销售 |
| realtime | `order-monitor` | 订单实时监控 | 后续订单监控 |
| t1 | `daily-report` | T-1 日报 | 后续昨日数据日报 |
| t1 | `review` | T-1 复核 | 后续复核任务 |

如果新增目录，先在业务文档中说明原因，再由平台负责人决定是否加入平台展示文案。

### 1.3 自动化任务

任务是可独立运行、可独立测试、可独立交付的最小业务单元。一个任务必须有：

- 独立任务目录。
- 独立命令入口。
- 独立测试目录。
- 独立迁移文档。
- 独立 registry。
- 独立资源锁和交付建议。

不要把多个完整业务写进同一个 runner。

## 2. 标准目录

新任务必须按下面结构组织：

```text
packages/<domain>-processing/
  <domain>_automation/
    common/
      README.md
    tasks/
      README.md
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

registry/
  <domain>/
    <folder>/
      <task_id>.yaml

docs/
  tasks/
    <domain>/
      <folder>/
        <task_id>-migration.md
```

命名规则：

- `task_name` 用 Python 友好的下划线，例如 `taobao_eleme_invoice`。
- `task_id` 用平台和 GitHub 友好的短横线，例如 `finance-taobao-eleme-invoice`。
- 脚本入口用 `scripts/run_<task_name>.py`。
- 测试目录用 `tests/<task_name>/`。
- 迁移文档用 `docs/tasks/<domain>/<folder>/<task_id>-migration.md`。

## 3. 财务域规划

当前财务域不是一个任务，而是一组任务。已接入和规划中的任务如下：

| task_id | task_name | folder | 状态 |
| --- | --- | --- | --- |
| `finance-weekly-export` | `weekly_export` | `weekly-billing` | 已跑通，当前首个试点任务。 |
| `finance-taobao-eleme-invoice` | `taobao_eleme_invoice` | `invoice` | 下一个迁移任务，淘宝端/饿了么财务开发票。 |

财务域后续新增任务时，应该继续放在 `packages/finance-processing` 下的独立任务目录，而不是新建一个新的 `finance-processing-*` 包。

## 4. Registry 规划

registry 按业务域和业务目录分层：

```text
registry/finance/weekly-billing/finance-weekly-export.yaml
registry/finance/invoice/finance-taobao-eleme-invoice.yaml
registry/realtime/store-sales/realtime-store-sales.yaml
registry/t1/daily-report/t1-daily-report.yaml
```

平台会递归读取 `registry/**/*.yaml`，所以后续新增任务不需要把所有 YAML 堆在 `registry` 根目录。

每个 registry 文件必须声明：

- `id`
- `name`
- `category`
- `folder`
- `description`
- `owner`
- `enabled`
- `schedule`
- `runtime`
- `working_directory`
- `command`
- `outputs`
- `resources`
- `retry`

其中 `category` 必须和业务域一致，`folder` 必须和 registry 文件路径一致。

## 5. Docs 规划

通用方法论文档继续放在 `docs/` 根目录，例如：

- `docs/development-preparation.md`
- `docs/coworker-development-mechanism.md`
- `docs/migration-deliverable-standard.md`
- `docs/rpa-migration-pitfalls-and-solutions.md`

具体业务迁移文档放到：

```text
docs/tasks/<domain>/<folder>/<task_id>-migration.md
```

已有的财务周账单文档可以继续作为历史试点参考；新业务从现在开始使用分层路径。

## 6. 代码边界

### 6.1 common

`common` 只能放跨多个任务确认可复用的能力，例如：

- 浏览器启动和 CDP 检查。
- 通用日期函数。
- 通用下载文件稳定性检查。
- 通用 manifest。
- 通用 Excel/zip 校验。

不要因为一个任务里有两个函数就提前放 common。至少两个任务真实复用后，再提升为 common。

### 6.2 tasks

`tasks/<task_name>` 放当前任务自己的业务流程：

- 页面点击顺序。
- 平台 URL。
- 平台专用弹窗处理。
- 平台专用导出记录匹配。
- 当前任务专用文件处理。
- 当前任务专用 manifest 字段。

如果另一个任务需要复用，先复制清楚业务差异，跑通后再抽 common。

### 6.3 scripts

`scripts/run_<task_name>.py` 是人工和平台都能调用的命令入口。它只做：

- 参数解析。
- 本地配置读取。
- 创建任务配置。
- 调用 `tasks/<task_name>/runner.py`。
- 输出 manifest 或 JSON 摘要。

脚本入口不要堆页面点击逻辑。

### 6.4 tests

每个任务要有自己的测试目录：

```text
tests/<task_name>/
```

至少覆盖：

- 日期/业务范围。
- 关键筛选和请求参数。
- 导出记录匹配。
- 文件处理。
- 幂等和防重复提交。
- manifest 或交付结果。

## 7. 平台接入边界

开发同事默认只提交脚本仓库里的：

- 任务代码。
- 任务测试。
- 任务迁移文档。
- 非敏感 registry 草案。
- 长期坑库和 Skill 更新。

平台负责人负责把已验收任务接入 `RPA-automation-platform`，包括：

- 平台目录展示。
- Worker 调度。
- 交付路由。
- 运行记录。
- 文件中心。
- 服务器控制台。

普通迁移同事不要因为新增任务就随意修改平台页面。

## 8. 禁止事项

- 不要把多个业务写进一个 runner。
- 不要把多个任务的测试混在一个测试文件里。
- 不要把 registry YAML 都堆在根目录。
- 不要把真实文件、输出目录、Chrome Profile、Cookie、Token、Webhook、群 ID 提交到 GitHub。
- 不要把平台页面当成每个同事都能自由改的地方。
- 不要把财务周账单当成所有财务任务的唯一模板。它是参考实现，不是业务流程模板。
