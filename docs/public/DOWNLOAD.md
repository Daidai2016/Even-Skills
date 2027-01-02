# 技能下载与本地试用

[首页](../../README.md) · [快速上手](QUICKSTART.md) · [图解示例](PREVIEWS.md) · [兼容性](COMPATIBILITY.md) · [常见问题](FAQ.md)

**[下载全部源码 ZIP](https://github.com/Daidai2016/Even-Skills/archive/refs/heads/main.zip)**　[查看技能目录](CATALOG.md) · [详细安装说明](INSTALL.md) · [使用与授权](../../LICENSE)

此链接下载 GitHub 上 `main` 分支的源码，内容会随提交更新。需要复现特定版本时请记录提交号。当前没有已发布的独立 ZIP。下方的示意图和练习可直接阅读。

## 只取一个技能

解压源码 ZIP，按下表找到所需目录。目录链接用于浏览文件。独立技能要保留整个文件夹及内部结构，插件和视频工具另有要求。只查看或复制允许使用的源码无需运行构建命令。

| 名称与用法 | 源码或配套说明 | 需要准备什么 |
| --- | --- | --- |
| [白无常中文艺术字](skills/chinese-lettering.md) | [中文艺术字目录](../../AI_Skills/chinese-lettering/) | 文字方案可先读，出图另需绘图工具 |
| [图片提示词反推](skills/image-prompt-reverse.md) | [图片反推目录](../../AI_Skills/image-prompt-reverse/) | 需读图能力，保留 references |
| [大画面制作与交付预检](skills/large-format-preflight.md) | [预检目录](../../AI_Skills/large-format-preflight/) | v0.1.3-r1 仅内部验收，手动调用 |
| [Blender 产品摄影与包装](skills/even-blender.md) | [产品摄影目录](../../AI_Skills/even-blender/) | 文字评审可单用，渲染另备 Blender 和接口 |
| [照片故事化转绘](skills/photo-story.md) | [视觉插件说明](plugins/README.md) | 依赖完整视觉插件和图像编辑能力 |
| [东方仙侠视觉导演](skills/xianxia-visual-director.md) | [来源说明](../../AI_Skills/xianxia-visual-director-main/README.md) | 仅展示，许可待核，暂不打包 |
| [视频深度图与骨架转换](skills/video-depth-pose.md) | [视频工具目录](../../AI_Skills/video-depth-pose/) | 另备 Python、依赖和两组模型权重 |
| [创意实验评审](skills/promote-creative-workflow.md) | [评审目录](../../AI_Skills/promote-creative-workflow/) | 文字评审可单用，勿与同名插件重复加载 |

**插件单独处理。** 源码 ZIP 中的 `plugins/` 只有清单。照片转绘需要视觉插件的共享资料，创意实验评审可选独立技能或工作流插件。请查看[插件结构](plugins/README.md)和[安装说明](INSTALL.md)。视频转换不附模型或权重。

## 本地构建和版本校验

[候选 ZIP 校验值](SHA256SUMS.txt)只适用于按[登记版本](distribution/registry/versions.json)构建的同名文件，不适用于 GitHub 源码 ZIP 或单个源码文件。构建成功不代表获得发布许可。

<details>
<summary>展开维护者说明、构建命令与历史版本</summary>

当前候选可用完整、未经改动的源码构建。复建历史版本时，当前源码 ZIP 可能缺少旧文件，请用包含锁定提交的完整 Git 克隆。参阅[构建与校验](distribution/README.md)。

日常开发先看[维护清单](MAINTENANCE.md)。需要准备分发时，再查[开发隔离、历史复建和授权范围](distribution/DEVELOPMENT.md)。

已有完整预演目录时，请用[独立交付校验器](distribution/GOVERNANCE.md)核对五个文件。工具和清单摘要须另从可信来源取得。

如需在隔离环境核验候选，参阅[本地交付预演](distribution/REHEARSAL.md)。`prepare` 生成带校验器与说明的本地副本。当前没有对外发布的分发包。

目前提供源码与本地候选构建。没有发布预构建 ZIP。大画面交付预检的登记版本为 v0.1.3 r1，其余五个独立技能候选为 v0.1.0 r1，授权均待核。

| 任务 | 源码 | 本地构建 ID | 所需条件 |
| --- | --- | --- | --- |
| [大画面交付预检](skills/large-format-preflight.md) | [源码 v0.1.3](../../AI_Skills/large-format-preflight/) | `large-format-preflight` | 手动输入订单或粘贴脱敏画板报告 |
| [比较中文标题的字形](skills/chinese-lettering.md) | [中文艺术字](../../AI_Skills/chinese-lettering/) | `chinese-lettering` | 手动调用，出图另需图像工具 |
| [从图片提炼绘图描述](skills/image-prompt-reverse.md) | [图片提示词反推](../../AI_Skills/image-prompt-reverse/) | `image-prompt-reverse` | 可读图的助手 |
| [产品摄影与包装](skills/even-blender.md) | [Blender 技能](../../AI_Skills/even-blender/) | `even-blender` | 文字评审可单用，执行场景另需 Blender 与接口 |
| [评审创意实验](skills/promote-creative-workflow.md) | [独立工作流技能](../../AI_Skills/promote-creative-workflow/) | `promote-creative-workflow` | 评审可单用，脚本校验另需 Git 与 Windows PowerShell |

## 大画面制作与交付预检 · v0.1.3-r1

[当前候选 v0.1.3-r1](distribution/recipes/large-format-preflight/v0.1.3-r1.json)锁定源码提交 `2ed3373`，使用格式 3 和独立的[限制性条款与审批流程](distribution/RELEASE.md)。已在限定环境完成 16 项、34 次宿主回归。差异表的五列单位专项通过，部分判定用语和报告复制指引仍需[修订](MAINTENANCE.md)。仅供内部验收。正式授权、人工审核和对外发布均未完成。 [历史候选 v0.1.2-r1](distribution/recipes/large-format-preflight/v0.1.2-r1.json)仍可按原规则复建。源文件中的开发状态描述其冻结时间，当前候选以版本表和本页摘要为准。

[v0.1.1-r1](distribution/recipes/large-format-preflight/v0.1.1-r1.json) 的宿主回归仅覆盖该版。[v0.1.0-r1](distribution/recipes/large-format-preflight/v0.1.0-r1.json) 曾误推位图倍率或漏列目标 ICC，未通过真机验收。

从仓库根目录使用 Python 3.10 或更新版本。`build` 和 `verify` 使用当前候选，`version-check` 比对全部登记版本。`rebuild` 按版本分别还原，保留独立的 ZIP、校验文件和报告。

```sh
python -IB docs/public/distribution/build.py build large-format-preflight
python -IB docs/public/distribution/build.py verify large-format-preflight
python -IB docs/public/distribution/build.py version-check large-format-preflight
python -IB docs/public/distribution/build.py rebuild large-format-preflight v0.1.0-r1 --save
python -IB docs/public/distribution/build.py rebuild large-format-preflight v0.1.1-r1 --save
python -IB docs/public/distribution/build.py rebuild large-format-preflight v0.1.2-r1 --save
python -IB docs/public/distribution/build.py rebuild large-format-preflight v0.1.3-r1 --save
```

对照 `work/distribution/packages/` 和 `work/distribution/rebuilds/large-format-preflight/<版本>/` 中的文件。ZIP 的 SHA-256 应与下表一致。

| 版本 | SHA-256 |
| --- | --- |
| v0.1.3-r1 | `e25a746417a0fd6bcfaac58907cb2a959dc6a8111bf3f0d6851fe3951abc3620` |
| v0.1.2-r1 | `b03c54f5aaa930689646b771da10f9cbef0632759498e9d3f98440e1324c90aa` |
| v0.1.1-r1 | `48911e82fe1e8bbfdd2de98433dd1be9ce98c74bd33c0b95ac91db27582a9890` |
| v0.1.0-r1 | `57918890c2f76685dc41dec73c5124449d8f81cfdb9066c0bb00be7a89ea2fdc` |

请按[回归手册](distribution/HOST_TESTING.md)核对任务身份与隔离范围。不要沿用旧验收结论或授权依据。

## 取得一份候选包

在完整仓库根目录用 Python 3.10 或更高版本运行下列命令。可将两条命令末尾的 ID 一起换成表中其他项。

```sh
python -IB docs/public/distribution/build.py build chinese-lettering
python -IB docs/public/distribution/verify.py chinese-lettering
```

打开 `work/distribution/packages/` 中对应的 ZIP，解压后先读外层 `README.md`。只复制里面与技能 ID 同名的目录到测试项目的技能搜索路径，保留界面文件与参考资料。遇到同名目录先停止，另用空白测试项目。确认手动调用和示例可用，再按需保留。试用完成后移出自己放入的目录。

如需一起验证中文艺术字与图片提示词反推，使用 `build.py bundle skill-pilots`。合集中的两个子目录各有说明，按说明分别选择要试用的技能。包内记录为本地候选，不含模型、私人环境或整套市场。

## 专业技能试用

两个专业技能需单独构建。解压后先看 `DEPENDENCIES.md` 和 `EXAMPLES.md`。Blender 包附原始 MIT 许可及 13 份专题资料，工作站的专用启动器不随包提供。创意实验评审包内的 `example-project/` 用于复测项目结构，复制技能时请将它留在外层。脚本只检查章节和目录，安装或调用技能不会自动运行它。

## 构建完整插件

[视觉插件](plugins/README.md) 0.10.0 随附照片转绘与全部共享资料。工作流插件 0.1.5 附评审技能与原始校验脚本。视觉插件为 r1，工作流插件为 r2，均为本地候选，待宿主和授权验收。

```sh
python -IB docs/public/distribution/build.py build codex-design-visuals
python -IB docs/public/distribution/verify.py codex-design-visuals
python -IB docs/public/distribution/build.py build codex-design-workflows
python -IB docs/public/distribution/verify.py codex-design-workflows
```

解压后先读 `INSTALL.md`。只在独立环境加载内层插件目录，保留隐藏清单。不要按单个技能的复制流程安装插件。工作流插件与独立评审技能请二选一。

## 视频转换独立候选

```sh
python -IB docs/public/distribution/build.py build video-depth-pose
python -IB docs/public/distribution/verify.py video-depth-pose
```

解压后先读 INSTALL.md 和 MODELS.md。[独立试用](skills/video-depth-pose.md)支持命令行和手动调用。自备 Python 环境和本地模型。使用新目录，对应的报告不包含原始路径。试验前确认视频和模型的使用权限。

运行 `python -IB docs/public/distribution/build.py catalog` 可刷新本地候选目录。详见[验收记录与版本](distribution/README.md)。

## 暂缓打包

- [照片转绘](skills/photo-story.md)随视觉插件提供，暂不拆分为普通技能。
- [东方仙侠视觉导演](skills/xianxia-visual-director.md)待确认来源授权。

详见[来源与许可](THIRD_PARTY.md)。

</details>
