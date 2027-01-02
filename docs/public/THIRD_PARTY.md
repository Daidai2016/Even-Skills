# 来源与许可记录

[首页](../../README.md) · [技能目录](CATALOG.md)

另见[组件来源清单](distribution/provenance/components.json)、[依赖记录](distribution/provenance/dependencies.json)与[必须保留的声明](distribution/provenance/notices.json)。`license-check` 检查登记缺项，实际许可范围仍须人工核实。

[授权验收记录](distribution/REHEARSAL.md)需分别核对原始来源、许可范围和再分发权。证据仅留在本地，不能随候选包流转。校验通过不授予再分发权。

本页记录当前源码树能确认的来源及缺口。仓库尚未选择统一许可证。使用、修改或再分发前，应核对涉及的具体文件、外部依赖和输入素材。

| 组件 | 可核对的依据 | 分享前要做什么 |
| --- | --- | --- |
| [大画面制作与交付预检](skills/large-format-preflight.md) | 本仓原创规则与合成样例，署名 Even (Daidai2016)，AI 辅助，正式授权待核 | 订单和图片另核，商用与再分发均待确认 |
| Blender 产品摄影与包装 | [MIT 许可原文](../../AI_Skills/even-blender/LICENSE.txt)，署名 blender-skills contributors | 保留原版权与许可文本，工程模型、字体及贴图另查 |
| 照片故事化转绘 | [技法来源与 MIT 声明](../../AI_Skills/Graphic_Design/references/routes/photo-story/NOTICE.txt)，列出 iotate/photo-story 的具体修订及参考文件 | 随相关技法资料保留声明，分别确认照片和其他插件文件的许可 |
| 东方仙侠视觉导演 | [随附说明](../../AI_Skills/xianxia-visual-director-main/README.md)指向 liyue-aigc/xianxia-visual-director，注明暂未附带开源许可证 | 暂列来源展示，授权范围确认前不纳入独立发行包 |
| 深度图与骨架转换 | [Python 依赖清单](../../AI_Skills/video-depth-pose/scripts/requirements.txt)，另需深度与姿态模型 | 脚本、依赖、权重和输入视频分别核对，候选包仅包含适配后的程序与说明，不附权重、外部程序和视频。预检不会判断模型的可信性或授权 |
| 中文艺术字、图片提示词反推、创意实验评审 | 对应源码目录内未见单独许可文件 | 核对作者、参考来源及授权，界面名称不代表权属 |

## 插件试用边界

视觉插件保留原始技法声明，其许可范围不自动覆盖其他资料。工作流插件保留技能和脚本的来源版本。独立组装和校验不授予转发权限。

## 新增来源如何记录

写明组件、上游作者与项目、取得版本、采用范围、修改内容、许可原文位置和需附带的声明。若资料不足，标明缺口和暂停分发的范围。不要将某一子目录的许可证延伸到全仓。
