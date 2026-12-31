# 技能下载与本地试用

[首页](../../README.md) · [全部技能](CATALOG.md) · [安装说明](INSTALL.md) · [构建与校验](distribution/README.md)

目前提供源码与本地候选构建。没有发布预构建 ZIP。两个试点均为 v0.1.0 r1，尚待授权核对及独立宿主验收。

| 任务 | 源码 | 本地构建 ID | 所需条件 |
| --- | --- | --- | --- |
| [比较中文标题的字形](skills/chinese-lettering.md) | [中文艺术字](../../AI_Skills/chinese-lettering/) | `chinese-lettering` | 手动调用，出图另需图像工具 |
| [从图片提炼绘图描述](skills/image-prompt-reverse.md) | [图片提示词反推](../../AI_Skills/image-prompt-reverse/) | `image-prompt-reverse` | 可读图的助手 |

## 取得一份候选包

在完整仓库根目录用 Python 3.10 或更高版本运行下列命令。可将最后的 ID 换成表中另一项。

```sh
python -IB docs/public/distribution/build.py build chinese-lettering
python -IB docs/public/distribution/verify.py chinese-lettering
```

打开 `work/distribution/packages/` 中对应的 ZIP，解压后先读外层 `README.md`。只复制里面与技能 ID 同名的目录到测试项目的技能搜索路径，保留界面文件与参考资料。遇到同名目录先停止，另用空白测试项目。确认手动调用和示例可用，再按需保留。试用完成后移出自己放入的目录。

如需一起验证两项，使用 `build.py bundle skill-pilots`。合集中的两个子目录各有说明，按说明分别选择要试用的技能。包内记录为本地候选，不含模型、私人环境或整套市场。

## 暂缓打包

- [Blender](skills/even-blender.md) 和[视频转换](skills/video-depth-pose.md)仍需验证外部执行环境、模型或接口。
- [照片转绘](skills/photo-story.md)需完整共享资料，[创意实验评审](skills/promote-creative-workflow.md)还需确认项目布局和插件安装条件。
- [东方仙侠视觉导演](skills/xianxia-visual-director.md)待确认来源授权。

详见[来源与许可](THIRD_PARTY.md)。
