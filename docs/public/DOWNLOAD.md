# 技能下载与本地试用

[首页](../../README.md) · [全部技能](CATALOG.md) · [安装说明](INSTALL.md) · [构建与校验](distribution/README.md)

目前提供源码与本地候选构建。没有发布预构建 ZIP。四个本地候选均为 v0.1.0 r1，尚待授权核对及独立宿主验收。

| 任务 | 源码 | 本地构建 ID | 所需条件 |
| --- | --- | --- | --- |
| [比较中文标题的字形](skills/chinese-lettering.md) | [中文艺术字](../../AI_Skills/chinese-lettering/) | `chinese-lettering` | 手动调用，出图另需图像工具 |
| [从图片提炼绘图描述](skills/image-prompt-reverse.md) | [图片提示词反推](../../AI_Skills/image-prompt-reverse/) | `image-prompt-reverse` | 可读图的助手 |
| [产品摄影与包装](skills/even-blender.md) | [Blender 技能](../../AI_Skills/even-blender/) | `even-blender` | 文字评审可单用，执行场景另需 Blender 与接口 |
| [评审创意实验](skills/promote-creative-workflow.md) | [独立工作流技能](../../AI_Skills/promote-creative-workflow/) | `promote-creative-workflow` | 评审可单用，脚本校验另需 Git 与 Windows PowerShell |

## 取得一份候选包

在完整仓库根目录用 Python 3.10 或更高版本运行下列命令。可将两条命令末尾的 ID 一起换成表中其他项。

```sh
python -IB docs/public/distribution/build.py build chinese-lettering
python -IB docs/public/distribution/verify.py chinese-lettering
```

打开 `work/distribution/packages/` 中对应的 ZIP，解压后先读外层 `README.md`。只复制里面与技能 ID 同名的目录到测试项目的技能搜索路径，保留界面文件与参考资料。遇到同名目录先停止，另用空白测试项目。确认手动调用和示例可用，再按需保留。试用完成后移出自己放入的目录。

如需一起验证中文艺术字与图片提示词反推，使用 `build.py bundle skill-pilots`。合集中的两个子目录各有说明，按说明分别选择要试用的技能。包内记录为本地候选，不含模型、私人环境或整套市场。

## 专业技能试用

两个新增候选需单独构建。解压后先看 `DEPENDENCIES.md` 和 `EXAMPLES.md`。Blender 包附原始 MIT 许可及 13 份专题资料，工作站的专用启动器不随包提供。创意实验评审包内的 `example-project/` 用于复测项目结构，复制技能时请将它留在外层。脚本只检查章节和目录，安装或调用技能不会自动运行它。

## 暂缓打包

- [视频转换](skills/video-depth-pose.md)仍需验证外部执行环境、模型或接口。
- [照片转绘](skills/photo-story.md)需完整共享资料，[工作流插件](plugins/README.md)仍需单独验证安装，独立技能包不包含插件。
- [东方仙侠视觉导演](skills/xianxia-visual-director.md)待确认来源授权。

详见[来源与许可](THIRD_PARTY.md)。
