# Even-Skills

这里收录八个技能的源码、参考资料和示例，覆盖设计预检、创意设计、图像与视频处理。可按任务选择单个技能，依赖共享资料的技能请先看插件说明。

**[下载与本地试用](docs/public/DOWNLOAD.md) · [浏览全部技能](docs/public/CATALOG.md) · [获取与安装](docs/public/INSTALL.md) · [查看示例](docs/public/examples/README.md)**

目前提供源码和本地候选，尚未发布预构建 ZIP。使用前先查各项的依赖、来源和许可。

## 从一个任务开始

| 想做什么 | 先看这里 | 需要准备 |
| --- | --- | --- |
| 核对展板订单、画板尺寸与有效 PPI | [大画面制作与交付预检](docs/public/skills/large-format-preflight.md) | 脱敏文字或画板报告，手动调用 |
| 比较中文标题的三种字形 | [白无常中文艺术字](docs/public/skills/chinese-lettering.md) | 原文、载体与阅读距离 |
| 把画面拆成可复用的绘图描述 | [图片提示词反推](docs/public/skills/image-prompt-reverse.md) | 参考图、可读图的助手 |
| 设计仙侠场景的镜头和尺度 | [东方仙侠视觉导演](docs/public/skills/xianxia-visual-director.md) | 场景构想，先核对来源与许可 |
| 保留构图，把照片转为插画 | [照片故事化转绘](docs/public/skills/photo-story.md) | 原照、技法、完整插件环境 |
| 对比两套产品摄影方案 | [Blender 产品摄影与包装](docs/public/skills/even-blender.md) | 产品规格，渲染另需 Blender |
| 检查视频中人物的姿态和遮挡 | [深度图与骨架转换](docs/public/skills/video-depth-pose.md) | Python 环境、权重、测试片段 |
| 判断实验能否复用 | [创意实验评审](docs/public/skills/promote-creative-workflow.md) | 输入、结果和失败记录 |

第一次试用可以从中文艺术字开始。准备「山间来信」四个字，要求只比较结构、笔画和留白。这样可以先检查助手能否识别技能，再决定是否需要图像工具。

## 开发与维护

- **日常开发**　从[新增技能](docs/public/CONTRIBUTING.md)开始，在独立项目里用脱敏输入验证。自用实验无需登记分发候选，也不会自动加入插件或受管清单。
- **准备分享**　按[维护清单](docs/public/MAINTENANCE.md)核对影响范围、独立构建、验收与授权。大画面预检的[当前候选状态](docs/public/DOWNLOAD.md)与随包开发记录分开维护。

## 源码范围

[AI_Skills](AI_Skills/) 存放技能源文件。[插件目录](plugins/) 只跟踪插件清单，源码下载包缺少生成后的插件内容。[插件结构说明](docs/public/plugins/README.md)列出了两个插件各自需要的文件。工作站的受管清单还包括外部项目与本地入口，下载本仓只能取得上表所列的源码。

所有条目均标注独立试用条件。当前未提供统一安装器或全仓许可证，复用前请查看[来源与许可](docs/public/THIRD_PARTY.md)。

[更新记录](docs/public/CHANGELOG.md) · [开发与贡献](docs/public/CONTRIBUTING.md) · [分发工具](docs/public/distribution/README.md)
