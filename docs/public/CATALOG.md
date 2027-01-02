# 技能目录

[快速上手](QUICKSTART.md) · [图解示例](PREVIEWS.md) · [兼容性](COMPATIBILITY.md) · [使用与授权](../../LICENSE)

[首页](../../README.md) · [下载与本地试用](DOWNLOAD.md) · [安装指南](INSTALL.md) · [插件结构](plugins/README.md) · [来源与许可](THIRD_PARTY.md)

[大画面制作与交付预检](skills/large-format-preflight.md) 已登记[当前候选 v0.1.3-r1](distribution/recipes/large-format-preflight/v0.1.3-r1.json)。已在单一宿主环境完成回归，已知输出限制见[维护清单](MAINTENANCE.md)。[历史候选 v0.1.2-r1](distribution/recipes/large-format-preflight/v0.1.2-r1.json)真机回归未通过，独立复制表格可能丢失单位。[历史候选 v0.1.1-r1](distribution/recipes/large-format-preflight/v0.1.1-r1.json) 已做该版真机回归，正式审核和授权待核。[旧候选 v0.1.0-r1](distribution/recipes/large-format-preflight/v0.1.0-r1.json) 未通过真机验收。四个修订均未加入合集或对外发布。

查看[专项验收与风险分级](distribution/ACCEPTANCE.md)可了解每类组件需要验证的范围。合集按成员最高风险处理。

用[送审条件与历史检查](distribution/REHEARSAL.md)区分当前候选、已替代修订和暂缓项。可构建仅表示能在本地组装，实际效果及再分发许可仍需分别核实。

本页按源码中的八个入口列出。工作流同时提供技能和插件入口，只计一次。插件与独立技能分别标注版本。可在[下载页](DOWNLOAD.md)查看六个独立技能候选包和两个插件候选包的构建方式。

| 技能 ID 与用法 | 获取范围 | 主要依赖或限制 | 独立验收 |
| --- | --- | --- | --- |
| [large-format-preflight](skills/large-format-preflight.md) | [完整目录](../../AI_Skills/large-format-preflight/) | v0.1.3-r1 仅手动调用，脚本可选 | 已完成限定环境回归，联动待修订，授权待核 |
| [chinese-lettering](skills/chinese-lettering.md) | [完整目录](../../AI_Skills/chinese-lettering/) | 文字方案可先试，出图另需图像工具 | 待验证 |
| [image-prompt-reverse](skills/image-prompt-reverse.md) | [完整目录](../../AI_Skills/image-prompt-reverse/) | 读图能力，保留 references | 待验证 |
| [xianxia-visual-director](skills/xianxia-visual-director.md) | [内层目录](../../AI_Skills/xianxia-visual-director-main/xianxia-visual-director/) | 来源说明未附开源许可，暂列展示 | 待核权 |
| [photo-story](skills/photo-story.md) | [入口](../../AI_Skills/Graphic_Design/skills/photo-story/)与[共享资料](../../AI_Skills/Graphic_Design/references/) | 视觉插件 0.10.0，含共享资料 | 宿主待验证 |
| [even-blender](skills/even-blender.md) | [完整目录](../../AI_Skills/even-blender/) | 独立候选 v0.1.0，渲染环境另备 | 宿主待验证 |
| [video-depth-pose](skills/video-depth-pose.md) | [完整目录](../../AI_Skills/video-depth-pose/) | 独立候选 v0.1.0，Python、两组权重，保留声音另需 FFmpeg | 推理待验证 |
| [promote-creative-workflow](skills/promote-creative-workflow.md) | [完整目录](../../AI_Skills/promote-creative-workflow/) | 独立候选 v0.1.0，插件 0.1.5 另行验证 | 宿主待验证 |

“待验证”指尚未在独立环境完成安装与任务复测。“待核权”指公开分发前需核对授权范围。版本号与源码存在均不能说明已通过验收。

[用同一个虚构项目比较不同技能](examples/README.md)
