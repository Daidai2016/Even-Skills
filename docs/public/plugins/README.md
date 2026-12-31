# 从插件清单找到源码

[技能目录](../CATALOG.md) · [获取指南](../INSTALL.md)

[市场清单](../../../.agents/plugins/marketplace.json)登记了两个插件。清单中的 `./skills/` 相对于各自的插件目录。下载本仓时，生成的技能副本和插件共享资料不会出现在该位置。

| 插件清单 | 源文件位置 | 完整插件内的相对位置 |
| --- | --- | --- |
| [codex-design-visuals 0.10.0](../../../plugins/codex-design-visuals/.codex-plugin/plugin.json) | [转绘入口](../../../AI_Skills/Graphic_Design/skills/photo-story/) | `skills/photo-story/` |
| 同一视觉插件 | [共享资料](../../../AI_Skills/Graphic_Design/references/) | `references/` |
| [codex-design-workflows 0.1.5](../../../plugins/codex-design-workflows/.codex-plugin/plugin.json) | [创意实验评审](../../../AI_Skills/promote-creative-workflow/) | `skills/promote-creative-workflow/` |

## 如何判断拿到的内容

只看到 `.codex-plugin/plugin.json` 时，可按上表阅读源文件。不要把空的插件目录当作可安装包。视觉插件的显式入口为 `$codex-design-visuals:photo-story`，需要在完整环境中使用。[工作流技能](../skills/promote-creative-workflow.md)另有独立源码入口。

验证分发包时应核对插件 ID、版本、入口文件、界面声明、包内相对引用与来源声明。分别记录是否能发现技能、能否运行示例以及人工评审结果。
