# 创意实验评审与能力晋级

[技能目录](../CATALOG.md) · [源码目录](../../../AI_Skills/promote-creative-workflow/) · [入口文件](../../../AI_Skills/promote-creative-workflow/SKILL.md) · [使用条件](../THIRD_PARTY.md)

准备目标、输入、输出、评价和失败记录。可以从[实验记录模板](../../../experiments/creative_experiment_record_template.md)开始。只评审文字时无需运行校验脚本。

## 判断一项实验能否复用

> $promote-creative-workflow 我用同一套布光试了三种包装，纸盒和磨砂瓶都清楚，亮膜包装有大块反光。请给出可复用步骤、适用边界、缺失证据和下一次对照实验，只输出意见。

检查建议是否保留了失败样本，是否区分可复用提示词、固定流程和仍需试验的步骤。只有成功图而没有过程时，先补输入与变量记录。

## 可选校验

[validate-promotion.ps1](../../../AI_Skills/promote-creative-workflow/scripts/validate-promotion.ps1) 需要 PowerShell、Git 和符合其目录约定的项目。它读取 `experiments/` 下的实验记录，并至少要求 `prompts/` 或 `workflows/` 下的一项候选文件。仅取得本技能目录无法满足完整项目校验条件。另见[工作流插件 0.1.5](../plugins/README.md)。
