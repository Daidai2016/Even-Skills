# Even-Skills

![设计技能集，字形、构图与交付预检](docs/public/assets/cover.png)

8 个设计技能，覆盖字形、图像、视频和大画面交付。可以先看图例，再按任务取用所需目录。

**[下载全部源码 ZIP](https://github.com/Daidai2016/Even-Skills/archive/refs/heads/main.zip)** · [快速上手](docs/public/QUICKSTART.md) · [图解示例](docs/public/PREVIEWS.md) · [按技能获取](docs/public/DOWNLOAD.md) · [English](docs/public/README_EN.md)

当前提供源码，尚未发布独立成品包。请先核对[使用与授权范围](LICENSE)和[兼容性](docs/public/COMPATIBILITY.md)。

## 按任务选择

| 想做什么 | 用法和提示词 | 先看示意图 |
| --- | --- | --- |
| 比较标题排法 | [白无常中文艺术字](docs/public/skills/chinese-lettering.md) | [山间来信](docs/public/assets/previews/chinese-lettering.png) |
| 从画面提取描述 | [图片提示词反推](docs/public/skills/image-prompt-reverse.md) | [一张静物图能告诉我们什么](docs/public/assets/previews/image-prompt-reverse.png) |
| 核对展板订单 | [大画面制作与交付预检](docs/public/skills/large-format-preflight.md) · 内部候选 | [右展板少了 100 mm](docs/public/assets/previews/large-format-preflight.png) |
| 规划产品布光 | [Blender 产品摄影与包装](docs/public/skills/even-blender.md) | [让两张产品照可以比较](docs/public/assets/previews/even-blender.png) |
| 保留构图做转绘 | [照片故事化转绘](docs/public/skills/photo-story.md) · 需完整插件 | [先对齐杯口和书角](docs/public/assets/previews/photo-story.png) |
| 设计场景尺度 | [东方仙侠视觉导演](docs/public/skills/xianxia-visual-director.md) · 仅展示 | [云海上的藏书楼](docs/public/assets/previews/xianxia-visual-director.png) |
| 检查姿态与遮挡 | [视频深度图与骨架转换](docs/public/skills/video-depth-pose.md) · 需模型 | [同一帧的两种读法](docs/public/assets/previews/video-depth-pose.png) |
| 整理实验结论 | [创意实验评审](docs/public/skills/promote-creative-workflow.md) | [先分清颜色与反光](docs/public/assets/previews/promote-creative-workflow.png) |

第一次看可以从[「山间来信」练习](docs/public/examples/README.md)开始。只想比较三种标题布局时，无需生成图片。

[技能目录](docs/public/CATALOG.md) · [安装与移除](docs/public/INSTALL.md) · [插件结构](docs/public/plugins/README.md) · [常见问题](docs/public/FAQ.md) · [更新记录](docs/public/CHANGELOG.md)

<details>
<summary>开发、维护与来源记录</summary>

## 开发与维护

- **日常开发**　从[新增技能](docs/public/CONTRIBUTING.md)开始，在独立项目里用脱敏输入验证。自用实验无需登记分发候选，也不会自动加入插件或受管清单。
- **准备分享**　按[维护清单](docs/public/MAINTENANCE.md)核对影响范围、独立构建、验收与授权。大画面预检的[当前候选状态](docs/public/DOWNLOAD.md)与随包开发记录分开维护。

## 源码范围

[AI_Skills](AI_Skills/) 存放技能源文件。[插件目录](plugins/) 只跟踪插件清单，源码下载包缺少生成后的插件内容。[插件结构说明](docs/public/plugins/README.md)列出了两个插件各自需要的文件。工作站的受管清单还包括外部项目与本地入口，下载本仓只能取得上表所列的源码。

所有条目均标注独立试用条件。当前未提供统一安装器或全仓许可证，复用前请查看[来源与许可](docs/public/THIRD_PARTY.md)。

[更新记录](docs/public/CHANGELOG.md) · [开发与贡献](docs/public/CONTRIBUTING.md) · [分发工具](docs/public/distribution/README.md)

</details>
