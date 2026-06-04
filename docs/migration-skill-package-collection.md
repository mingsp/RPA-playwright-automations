# SpanAI 迁移 Skill 包集合使用指南

本文定义影刀/XBot/RPA 迁移开发时应该使用哪些 Skill、什么时候使用、配套读取哪些文档。目标是把 Skill、业务迁移、新开发同事和自动化平台开发流程串起来，避免“有一堆 Skill 但不知道用哪个”。

## 1. 核心原则

1. 每个影刀迁移任务都必须先使用 `xbot-playwright-migration`。
2. 遇到真实运行失败时，先查长期坑库，再做新的根因分析。
3. 每完成一个完整业务，必须沉淀该业务遇到的问题、最终解决方案和可复用经验。
4. 有通用价值的经验要同步提炼到 Skill，不能只留在聊天记录里。
5. 每完成一个完整任务，必须维护一个任务级 Skill；每累计 3-5 个任务级 Skill，再做一次总 Skill 汇总。
6. 提交 GitHub 前必须检查文档沉淀、测试结果和敏感信息。
7. 开发前必须先完成 `docs/development-preparation.md`，再进入业务迁移开发。

## 2. Skill 包集合

| 场景 | 推荐 Skill/能力 | 必读文档 |
| --- | --- | --- |
| 所有影刀/XBot/RPA 迁移任务开始前 | `xbot-playwright-migration` | `skills/xbot-playwright-migration/SKILL.md` |
| 同事准备开始迁移前 | `xbot-playwright-migration` | `docs/repository-architecture.md`、`docs/development-preparation.md`、`docs/coworker-development-mechanism.md` |
| 分析影刀完整包、`.flow.json`、内嵌 Python | `xbot-playwright-migration` | `references/migration-preflight.md`、`references/xbot-flow-analysis.md` |
| 判断任务属于导出、接口监听、页面操作还是混合流程 | `xbot-playwright-migration` | `references/migration-patterns.md` |
| 处理远端导出、下载中心、重复提交、大文件等待 | `xbot-playwright-migration` | `references/async-export-idempotency.md`、`references/implementation-playbook.md` |
| 真实运行失败、页面卡住、流程反复重试 | `superpowers:systematic-debugging` + `xbot-playwright-migration` | `docs/rpa-migration-pitfalls-and-solutions.md`、`references/pitfall-ledger.md` |
| 准备交付给平台负责人 | `xbot-playwright-migration` | `docs/migration-deliverable-standard.md`、`references/platform-integration.md` |
| 平台负责人改造自动化平台页面、目录、任务视图、运行记录 | `ui-ux-pro-max`、`build-web-apps:frontend-testing-debugging` | `automation-platform/docs/application-development-mechanism.md` |
| 需要新增或优化迁移 Skill | `skill-creator`、`superpowers:writing-skills` | `skills/xbot-playwright-migration/`、`docs/rpa-migration-pitfalls-and-solutions.md` |
| 复用已完成的同类任务 | 对应 `skills/task-skills/<task_id>/SKILL.md` | 当前任务 README、迁移文档、长期坑库 |
| 完成前声明“已完成/已修复/可提交” | `superpowers:verification-before-completion` | 相关测试输出、验收记录、长期坑库更新记录 |
| GitHub 提交、PR、issue、协作开发 | `github:github` 或本地 Git 命令 | `automation-platform/docs/yingdao-app-migration-development-guide.md` 中的提交指令 |

说明：

- 如果某个外部 Skill 在当前 Codex 环境不可用，Codex 应说明不可用，并使用同等流程手工完成。
- `xbot-playwright-migration` 是业务迁移主 Skill，其他 Skill 是辅助能力。
- 长期坑库不是 Skill，但在失败排查和提交收尾时必须读取。
- 普通开发同事只负责本地迁移项目和交付包，不直接改造 `automation-platform`。平台接入由平台负责人统一处理。

## 3. 开发阶段使用顺序

### 3.1 迁移前置分析

让 Codex 使用：

```text
xbot-playwright-migration
```

必须读取：

```text
skills/xbot-playwright-migration/SKILL.md
skills/xbot-playwright-migration/references/migration-preflight.md
skills/xbot-playwright-migration/references/xbot-flow-analysis.md
skills/xbot-playwright-migration/references/pitfall-ledger.md
docs/rpa-migration-pitfalls-and-solutions.md
```

产出：

- 业务验收句。
- 影刀金标准流程。
- 内嵌 Python 作用分析。
- 迁移模式判断。
- 需要提前规避的历史坑。
- 仍需业务确认的问题。

### 3.2 设计实现计划

让 Codex 使用：

```text
xbot-playwright-migration
```

必须读取：

```text
skills/xbot-playwright-migration/references/migration-patterns.md
skills/xbot-playwright-migration/references/implementation-playbook.md
docs/migration-deliverable-standard.md
```

产出：

- 目录结构。
- 脚本入口。
- 公共模块和业务模块边界。
- Playwright 操作策略。
- 等待、弹窗、下载、幂等策略。
- 测试计划。
- 平台接入建议，不直接修改平台。

### 3.3 真实运行失败

让 Codex 使用：

```text
superpowers:systematic-debugging
xbot-playwright-migration
```

必须读取：

```text
docs/rpa-migration-pitfalls-and-solutions.md
skills/xbot-playwright-migration/references/pitfall-ledger.md
```

要求：

- 先判断是否命中历史坑。
- 命中历史坑时说明匹配依据和复用方案。
- 不命中时对照影刀金标准做新的根因分析。
- 禁止盲目反复刷新、重跑、重复提交导出。

### 3.4 交付给平台负责人

让 Codex 使用：

```text
xbot-playwright-migration
```

适用：

- 本地迁移脚本已经跑通。
- 需要把任务交给平台负责人统一接入自动化平台。
- 需要提供非敏感 registry 草案、资源锁、运行命令、环境变量 key、交付路由类型。

要求：

- 按 `docs/migration-deliverable-standard.md` 输出完整交付包。
- 不直接修改 `RPA-automation-platform`。
- 不写本机磁盘路径或真实密钥。
- 平台接入建议只写非敏感信息。

### 3.5 平台负责人页面或交互改造

这一阶段不属于普通迁移同事的默认职责。只有平台负责人或被明确授权的人才执行。

让 Codex 使用：

```text
ui-ux-pro-max
build-web-apps:frontend-testing-debugging
```

适用：

- 自动化目录。
- 任务详情。
- 运行记录。
- 文件中心。
- 系统管理。
- Worker 状态。
- 业务同事可视化页面。

要求：

- 页面展示业务语言，不展示选择器、CDP、本机路径、密钥。
- 任务按业务目录和业务分组组织。
- 平台页面要能支持后续更多财务、实时、T-1 任务继续接入。

### 3.6 更新 Skill 或经验库

让 Codex 使用：

```text
skill-creator
superpowers:writing-skills
```

适用：

- 迁移中发现了新的通用坑。
- 某类流程形成了稳定做法。
- 某个提示词可复用。
- 某个验收规则应该成为团队标准。

更新位置：

```text
docs/rpa-migration-pitfalls-and-solutions.md
skills/task-skills/<task_id>/SKILL.md
skills/xbot-playwright-migration/references/pitfall-ledger.md
skills/xbot-playwright-migration/references/prompt-templates.md
```

### 3.7 提交前验收

让 Codex 使用：

```text
superpowers:verification-before-completion
github:github
```

必须检查：

- 测试是否真的运行并通过。
- 真实运行是否完成业务验收。
- 平台运行是否完成。
- 如果普通迁移同事未被授权改平台，检查平台接入建议是否完整，而不是要求平台运行完成。
- 交付是否完成。
- 业务迁移文档是否更新。
- 长期坑库是否更新。
- Skill 是否需要更新。
- staged diff 是否有敏感信息。
- GitHub 账号是否符合要求。

## 4. 每个完整业务必须沉淀的内容

完成一个完整业务后，必须至少更新：

| 文档 | 内容 |
| --- | --- |
| 当前业务迁移文档 | 影刀金标准、迁移设计、真实运行验收、业务输出、剩余风险。 |
| 当前任务级 Skill | 任务金标准、复用入口、踩坑、验收结果、生产缺口。 |
| `docs/migration-deliverable-standard.md` | 交付标准；每个业务都要按它自查。 |
| `docs/rpa-migration-pitfalls-and-solutions.md` | 开发过程中遇到的问题、根因、最终解决方案、验证方式、复用条件。 |
| `skills/xbot-playwright-migration/references/pitfall-ledger.md` | 如果问题有通用价值，写入精简坑表。 |
| `skills/xbot-playwright-migration/references/prompt-templates.md` | 如果出现可复用的 Codex 指令，写入模板。 |

如果某次业务开发没有遇到新问题，也要在业务迁移文档中写明“本次没有新增通用坑”，避免提交时漏检。

任务级 Skill 的作用不是替代总 Skill，而是沉淀“这个任务如何迁移、如何测试、哪里容易错”。当任务级 Skill 累积到 3-5 个时，再把共同规则合并回总 Skill，避免总 Skill 过早膨胀。

## 5. 固定问题记录格式

写入长期坑库时使用固定格式：

```text
### 问题标题

- 首次记录日期：
- 业务/平台：
- 影响范围：
- 现象：
- 根因：
- 最终解决方案：
- 验证方式：
- 复用条件：
- 不适用情况：
- 后续建议：
```

要求：

- 不写真实账号、群 ID、Token、本机路径。
- 不写未经验证的猜测；如果必须写，标记为“待验证”。
- 解决方案要能被另一个同事或 Codex 复用。
- 如果后续发现更好的方案，要补充版本说明。

## 6. 推荐给 Codex 的总入口指令

新业务开始时可以直接使用：

```text
请按 SpanAI 迁移 Skill 包集合来协助我迁移这个影刀业务。

请先使用 xbot-playwright-migration，不要改代码。
请阅读：
1. skills/xbot-playwright-migration/SKILL.md
2. skills/xbot-playwright-migration/references/migration-preflight.md
3. skills/xbot-playwright-migration/references/xbot-flow-analysis.md
4. skills/xbot-playwright-migration/references/pitfall-ledger.md
5. docs/rpa-migration-pitfalls-and-solutions.md
6. docs/migration-deliverable-standard.md

然后基于我提供的影刀完整包、视频和业务说明，输出前置分析、影刀金标准流程、适用迁移模式、需要规避的历史坑、待确认问题和最终交付物清单。
确认前不要修改任何文件。
```

提交前可以使用：

```text
你必须帮我提交本次代码到 GitHub。

提交前请先使用 verification-before-completion 的方式检查：
1. 相关测试是否运行并通过。
2. 本次业务迁移文档是否更新。
3. docs/rpa-migration-pitfalls-and-solutions.md 是否记录了本次遇到的问题和解决方案。
4. 如果有通用经验，是否同步更新 xbot-playwright-migration 的 pitfall-ledger 或 prompt-templates。
5. staged diff 是否包含本机路径、账号、密钥、群 ID、Token、Webhook、Worker Token。
6. 每个完成的任务是否有 README、迁移文档、踩坑记录、任务级 Skill。
7. GitHub 账号是否是 202010917129。

检查通过后再提交并推送当前业务分支。
```
