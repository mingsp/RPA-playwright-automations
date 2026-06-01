# 淘宝饿了么财务开发票影刀迁移说明

## 1. 业务目标

待补充。用于记录淘宝/饿了么财务开发票任务的业务目标、输出结果和验收标准。

## 2. 影刀来源材料

本任务的本地资料目录：

```text
packages/finance-processing/finance_automation/tasks/taobao_eleme_invoice/source_materials/
```

真实影刀包、视频、截图和样例文件只放本地，不提交 GitHub。

## 3. 影刀金标准流程

待读取完整 Yingdao/XBot 包后补充。必须优先分析 `.dev/*.flow.json` 和引用的 Python，视频只做视觉确认。

## 4. Playwright 迁移设计

待补充。

## 5. 输入、输出和交付

待补充。

## 6. 本地运行方式

计划入口：

```powershell
conda activate qnh-playwright
python .\scripts\run_taobao_eleme_invoice.py
```

真实入口脚本实现前，registry 保持 `enabled: false`。

## 7. 本地真实验收结果

待补充。

## 8. 问题和解决方案

如果迁移中出现可复用问题，需要同步更新：

```text
docs/rpa-migration-pitfalls-and-solutions.md
skills/xbot-playwright-migration/references/pitfall-ledger.md
```

## 9. 平台接入建议

registry 草案：

```text
registry/finance/invoice/finance-taobao-eleme-invoice.yaml
```

当前默认禁用，待脚本实现、本地真实验收和平台负责人接入后再启用。

## 10. 剩余风险

待补充。
