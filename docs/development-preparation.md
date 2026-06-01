# 影刀迁移开发前准备清单

本文面向准备迁移影刀/XBot/RPA 任务的开发同事。目标是在正式让 Codex 写代码前，把账号、代码、Python 环境、浏览器登录态、影刀材料、Skill 和本地配置准备完整，避免开发中反复卡在环境问题上。

这份文档只写通用准备项。真实账号、密钥、群聊、Webhook、Cookie、本机目录、下载文件和业务数据不能写进 GitHub。

## 1. 开发前先理解三件事

### 1.1 开发目标

每个迁移任务的目标不是写一个能偶尔跑通的脚本，而是交付一个完整迁移项目：

- 能按影刀金标准完成业务动作。
- 能在开发同事自己的本机执行电脑上真实跑通。
- 能产出可校验的文件、接口数据、数据库数据或交付结果。
- 能通过测试和本地验收。
- 能按统一交付标准交给平台负责人接入自动化平台。

### 1.2 开发边界

开发同事默认负责 `RPA-playwright-automations` 里的业务迁移脚本、测试、迁移文档和交付包。

开发同事不直接改造 `RPA-automation-platform`。平台页面、任务目录、调度、Worker、文件中心、交付路由和服务器控制台由平台负责人统一接入，除非平台负责人明确授权。

### 1.3 效率预期

有 Codex、影刀完整包、迁移 Skill、历史财务试点代码和长期坑库后，开发效率会比“只看视频猜流程”高很多，因为：

- Codex 可以先读 `.dev/*.flow.json` 和内嵌 Python，把影刀真实流程还原出来。
- Skill 会强制前置分析、历史坑检查、异步导出幂等、敏感信息隔离和交付标准。
- 财务周数据任务已经提供了真实可参考的 Playwright 迁移样例。
- 长期坑库记录了已经踩过并修复成功的问题。

但这不是全自动迁移。开发同事仍需要准备材料、确认业务口径、提供本地登录环境、真实运行并验收结果。

## 2. GitHub 和本地代码准备

### 2.1 必要仓库

主要开发仓库：

```text
codewith1024/RPA-playwright-automations
```

作用：

- 存放 Playwright 自动化脚本。
- 存放财务、实时、T-1 等业务包。
- 存放迁移 Skill 包。
- 存放迁移文档、长期坑库和交付标准。

平台仓库：

```text
codewith1024/RPA-automation-platform
```

作用：

- 存放自动化平台前后端。
- 存放服务器控制台、Worker 通信、任务目录、运行记录和平台文档。
- 普通迁移同事默认只阅读，不直接改造。

### 2.2 推荐 clone 顺序

先 clone 脚本仓库：

```powershell
git clone https://github.com/codewith1024/RPA-playwright-automations.git
cd RPA-playwright-automations
git status -sb
```

如果需要阅读平台文档，再 clone 平台仓库：

```powershell
git clone https://github.com/codewith1024/RPA-automation-platform.git
cd RPA-automation-platform
git status -sb
```

### 2.3 分支准备

每个同事在 Codex 设置里建议配置自己的分支前缀，例如：

```text
yilei/
shuxin/
```

每个新业务单独开分支。示例：

```powershell
git switch -c yilei/finance-invoice-migration
```

一个分支只做一个完整业务迁移或一个明确问题修复，不要把多个业务混在一起。

## 3. Python 环境准备

### 3.1 标准环境名

团队当前推荐使用 Conda 环境：

```powershell
conda activate qnh-playwright
```

如果本机还没有这个环境，可以创建一个等价环境：

```powershell
conda create -n qnh-playwright python=3.11 -y
conda activate qnh-playwright
python -m pip install --upgrade pip
```

说明：

- `conda create -n qnh-playwright`：创建名为 `qnh-playwright` 的环境。
- `python=3.11`：指定 Python 版本。
- `-y`：自动确认创建过程中的提示。
- `python -m pip install --upgrade pip`：升级当前环境里的 pip。

### 3.2 安装业务包依赖

进入脚本仓库后，根据业务域安装依赖。当前已跑通的财务包依赖安装命令是：

```powershell
cd RPA-playwright-automations
python -m pip install -r packages/finance-processing/requirements.txt
```

后续如果新增实时或 T-1 业务包，应在对应业务包下维护自己的 `requirements.txt`，并按同样方式安装：

```powershell
python -m pip install -r packages/realtime-processing/requirements.txt
python -m pip install -r packages/t1-processing/requirements.txt
```

如果某个业务包还没有 `requirements.txt`，应先让 Codex 补齐依赖说明，再进入真实开发。

### 3.3 校验 Python 环境

运行：

```powershell
python --version
python -m pip --version
python -c "import playwright; print('playwright ok')"
```

如果 `import playwright` 失败，说明当前 Python 环境没有安装 Playwright 依赖，应重新安装业务包依赖。

### 3.4 Playwright 浏览器说明

当前迁移优先使用本机已登录的 Google Chrome，通过本机 Chrome Profile 或 CDP 方式执行真实业务页面。

如果某个任务明确需要 Playwright 自带浏览器，可运行：

```powershell
python -m playwright install chromium
```

但涉及商家后台登录态、人工可视化排查、账号已登录环境的任务，优先使用本机 Chrome，而不是无登录态的新浏览器。

## 4. Chrome 和登录态准备

开发前需要确认：

- 本机已安装 Google Chrome。
- 业务平台账号可以在本机 Chrome 中正常访问。
- 如果任务依赖已登录状态，先手动登录并确认页面可打开。
- 登录态属于本机运行环境，不能提交到 GitHub。
- 不要提交 Chrome Profile、Cookie、缓存、下载文件或截图里的敏感信息。

本机登录态是否稳定，取决于业务平台自己的登录有效期、风控策略和浏览器 Profile。迁移脚本可以复用本机登录态，但不能保证账号永不过期。遇到登录失效时，应先人工登录，再运行脚本。

## 5. 本地配置准备

### 5.1 配置原则

本地配置只放在本机环境变量或本地忽略文件里，不提交到 GitHub。

可以进 GitHub：

- 环境变量 key。
- 示例配置文件。
- 非敏感路由 ID。
- 非敏感任务 ID。

不能进 GitHub：

- 真实 Token。
- 真实 Webhook。
- 真实群 ID、chatId、openConversationId。
- 账号、密码、Cookie。
- 本机磁盘路径。
- 真实业务文件。

### 5.2 示例配置文件

脚本仓库提供了示例文件：

```text
env.example.ps1
```

同事可以参考它在本机创建自己的本地配置文件，例如：

```text
.env.local.ps1
```

本地配置文件必须加入 `.gitignore`，不能提交。

### 5.3 常见环境变量类型

不同任务需要的 key 不一样，常见类型包括：

```text
SPANAI_PYTHON
SPANAI_CDP_ENDPOINT
SPANAI_CHROME_EXECUTABLE
SPANAI_CHROME_USER_DATA_DIR
SPANAI_CHROME_PROFILE_DIRECTORY
SPANAI_<TASK>_OUTPUT_DIR
SPANAI_<PLATFORM>_<BUSINESS>_GROUP_ID
SPANAI_<DELIVERY>_ROUTE_ID
```

要求：

- 文档中只写 key，不写真实 value。
- 交付给平台负责人时，只说明“需要配置哪些 key”。
- 如果任务需要钉钉、数据库或接口交付，真实连接信息由平台负责人或本机安全配置维护。

## 6. 影刀材料准备

开发前尽量准备完整材料：

| 材料 | 是否必须 | 说明 |
| --- | --- | --- |
| 影刀完整包 | 强烈必须 | 首选依据，必须优先读 `.dev/*.flow.json` 和引用的 Python。 |
| 影刀视频 | 推荐 | 用于确认页面视觉动作、弹窗和等待节奏。 |
| 业务说明 | 必须 | 说明采集什么、采哪些平台、输出什么、交付到哪里。 |
| 输出样例 | 推荐 | Excel、zip、接口字段、数据库字段或截图。 |
| 登录环境 | 必须 | 哪台电脑能登录，使用哪个本机 Chrome 环境。 |
| 验收标准 | 必须 | 文件数量、字段、日期、账号范围、推送或入库成功标准。 |
| 异常说明 | 推荐 | 弹窗、验证码、下载慢、容量限制、平台维护等。 |

有完整影刀包时，禁止从视频逐帧猜流程。视频只是辅助确认，`.flow.json` 和内嵌 Python 才是已有业务的金标准。

## 7. Skill 包准备

脚本仓库已经包含团队迁移 Skill 包：

```text
skills/xbot-playwright-migration/
```

它包含：

- `SKILL.md`：主入口、迁移原则和强制流程。
- `references/`：前置分析、业务发现、影刀流程解析、迁移模式、实现手册、异步导出、坑库、平台交付、验收清单、提示词模板。

同事需要让 Codex 能发现这个 Skill。不同电脑的 Codex 技能目录可能不同，因此仓库不写某个人的本机安装路径。准备方式是：

1. 保留仓库中的 `skills/xbot-playwright-migration/` 作为团队标准来源。
2. 按自己 Codex 的本机技能目录，把该文件夹复制或安装到本机 Codex 可发现的位置。
3. 在新迁移任务开始时，明确告诉 Codex 使用 `xbot-playwright-migration`。

开发前先读：

```text
docs/repository-architecture.md
docs/migration-skill-package-collection.md
docs/xbot-migration-skill-quality-review.md
docs/rpa-migration-pitfalls-and-solutions.md
docs/migration-deliverable-standard.md
```

## 8. 本地验证准备

正式开发前，至少运行一次现有测试，确认环境可用：

```powershell
cd RPA-playwright-automations/packages/finance-processing
python -m pytest -q
```

如果测试跑不起来，先解决环境问题，再迁移新业务。不要在 Python 环境未确认时开始写业务流程。

## 9. 开发前就绪检查

开始让 Codex 写代码前，逐项确认：

- [ ] 已 clone `RPA-playwright-automations`。
- [ ] 如需阅读平台流程，已 clone 或能访问 `RPA-automation-platform`。
- [ ] 已创建独立业务分支。
- [ ] 已能激活 `qnh-playwright` 或等价 Python 环境。
- [ ] 已安装目标业务包依赖。
- [ ] `python --version`、`python -m pip --version` 正常。
- [ ] Playwright 依赖可 import。
- [ ] Google Chrome 已安装。
- [ ] 目标业务平台账号已在本机 Chrome 登录并可访问。
- [ ] 已准备影刀完整包，尤其是 `.dev/*.flow.json`。
- [ ] 已准备业务说明、输出要求和验收标准。
- [ ] 已确认真实密钥、群聊、账号、本机路径不会进 GitHub。
- [ ] 已安装或启用 `xbot-playwright-migration` Skill。
- [ ] 已阅读长期坑库和交付标准。

## 10. 开发前第一条 Codex 指令

准备完成后，可以给 Codex：

```text
请使用 xbot-playwright-migration skill 协助我迁移这个影刀业务，先不要写代码。

请先阅读：
1. skills/xbot-playwright-migration/SKILL.md
2. docs/migration-skill-package-collection.md
3. docs/rpa-migration-pitfalls-and-solutions.md
4. docs/migration-deliverable-standard.md

然后基于我提供的影刀完整包、视频、业务说明和输出样例，先输出：
1. 业务验收句。
2. 影刀金标准流程。
3. 内嵌 Python 的作用。
4. 迁移模式判断。
5. 需要规避的历史坑。
6. 仍需我确认的问题。
7. 最终交付物清单。

确认前不要修改任何文件。
```

如果 Codex 没有先读影刀完整包、长期坑库和交付标准，应暂停并让它重新按这个流程分析。
