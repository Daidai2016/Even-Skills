# 本地分发工具 · 1.9.1

[下载与试用](../DOWNLOAD.md) · [组件清单](packages.json) · [测试](tests/test_build.py)

[正式包格式与限制性授权审批](RELEASE.md)说明格式 3 的原包验收、人工审批和离线交付。旧配方与现有候选保持不变。

在本仓根目录运行。推荐 Python 3.10 或更高版本，只用标准库。Git 克隆还需要本地 Git 和锁定提交的完整对象。解压的源码目录可不安装 Git，但必须包含与清单摘要一致的全部输入。构建、检查和验证均可离线运行。

## 限制性授权核对

[用途与授权说明](RIGHTS.md)区分发布方依据、个人使用、项目交付和向他人转发。`rights-profile` 默认只读，加 `--example` 可在不填表的情况下查看示例。`rights-profile-check` 只检查受限范围的依据，不能替代 `rights-check`、`license-check` 或发布审批。当前候选的授权仍待核。

## 原创候选实测准备

见[真机案例与汇总](HOST_TESTING.md)和[逐用途授权](RIGHTS.md)。本地查询不会创建验收结论、启动软件或发布。

## 开发与授权

先读[隔离开发、版本复建和授权核对](DEVELOPMENT.md)。用 `sandbox` 创建空白实验目录，`version-check` 检查现有历史，`rights` 查看逐用途缺口。实际入口和本地工作目录分开维护。

## 登记、验收与交付预演

先读[本地预演指南](REHEARSAL.md)。`init` 与 `inspect` 用于新组件草稿，`readiness` 与 `evidence` 核对验收条件，`prepare` 生成本地交付副本，`history` 和 `release-plan` 复核版本、阻断原因和预计文件。所有候选继续关闭发布。

## 专项验收与交付复核

先读[专项验收与证据填写](ACCEPTANCE.md)和[来源、交付与版本复核](GOVERNANCE.md)。`standards`、`risk` 只查询规范和分级。`trial` 只在新目录还原候选。`release-check` 检查人工审批条件，不会对外发布。

## 最短流程

```sh
python -IB docs/public/distribution/build.py list
python -IB docs/public/distribution/build.py check
python -IB docs/public/distribution/build.py build chinese-lettering
python -IB docs/public/distribution/verify.py chinese-lettering
```

不加参数运行 `build.py` 可打开中文菜单。`check` 在内存构建所有试点与合集，并在临时目录逐一解包比对。输出中会单列暂缓项目及原因。

| 操作 | 在 `build.py` 后追加 | 说明 |
| --- | --- | --- |
| 单项 | `build image-prompt-reverse` | 生成另一项试用包 |
| 合集 | `bundle skill-pilots` | 按清单组合两个试点，保留各自使用说明 |
| 指定文件 | `verify chinese-lettering "候选包.zip"` | 文件名可变，内容必须与当前配方和来源逐字节一致 |
| 查记录 | `report chinese-lettering` | 复核磁盘上的包、校验值和报告，再显示详情 |

## 输出与可信范围

在 `work/distribution/` 下，`packages/` 保存候选 ZIP，`checksums/` 保存每包的 SHA-256，`reports/` 保存构建报告。运行不修改安装目录、源文件或用户配置。相同产物可重复运行，已有同名文件内容不一致时停止。报告里的 `hostTested` 固定为 `false`，不把静态验证当作宿主验收。

验证需要可信的本仓工具和清单。程序按来源重新组装期望 ZIP，先对比完整字节，再按允许的相对路径解压到临时目录复核。包内 `checksums.sha256` 列出其他文件的摘要，包外校验值覆盖整个 ZIP。校验值不能代替作者签名或授权。

## 版本与兼容

`schemaVersion` 表示清单版本，`packageFormat` 表示包内记录格式，`profile` 选择本仓已有规则。[普通技能](profiles/standard_skill.py)、[Blender](profiles/professional_skill.py) 和[工作流](profiles/workflow_skill.py) 分别限定文件范围。Blender 必须保留许可和 13 份参考资料。独立工作流技能只允许指定的校验脚本，以带 BOM 的 UTF-8 和 CRLF 打包。

工具仍可读取第一版清单。第二版将 `sourceCommit` 固定到每个组件和合集，顶层值供兼容旧清单使用。发布状态保持关闭。格式 1 复用原来的摘要规则，`PACKAGE.json` 中的 `builderVersion` 保留 1.0.0，以便重建旧包。运行中的工具版本见 `list`。格式 2 的 `builderVersion` 标记产物使用的规则。早期格式 2 条目沿用 1.1.0，插件和 Photoshop 专项条目保留 `buildRules` 1.2.0。仅升级工具不会改变旧版 ZIP。合集另列各成员的来源提交。

使用 1.2.0 规则时同时登记 `sourceVersion`、`riskLevel`、`sideEffects`、`sharedDependencies` 和 `conflicts`。这类候选只开放单项构建。`verification` 中的结构、模拟、宿主和人工验收分别留待记录，测试通过不会改写清单或授权发布。

## 两个专业技能

- `build even-blender` 生成独立技能、原始许可、拍摄练习和依赖说明。渲染参考里的工作站命令只适用于配套环境。
- `build promote-creative-workflow` 增加独立的示例项目。示例目录与技能并列，校验操作见包内 `DEPENDENCIES.md`。仅做文字评审无需 Git 或 PowerShell。
- [专项测试](tests/test_professional.py)在具备 Git for Windows 与 Windows PowerShell 时还会在临时项目实测脚本。测试只运行已复核摘要的脚本，子进程采用 RemoteSigned，不改变系统配置。缺少工具时该测试跳过。组织策略阻止脚本时保留限制，并记录未完成项。

## 两种插件

[插件规则](profiles/plugin.py)只允许[照片转绘](profiles/visual_plugin.py)与[创意评审](profiles/workflow_plugin.py)。每项从锁定的 Git 对象组装清单和完整插件文件。无 Git 时要保留隐藏目录和原始源码。插件内 PowerShell 与独立技能包均按 Windows 规则保留 UTF-8 BOM 并输出 CRLF，清单输入摘要仍按 Git 原始 LF 核对。插件外的安装指南、依赖与练习按 `templates` 的摘要校验，`documentation` 指向生成的 `INSTALL.md`。

只允许已登记的 `.codex-plugin/plugin.json`。Markdown 中跨目录的相对引用只能留在当前插件内。视觉资料中指定位置的两条外部阅读链接按完整地址核对，不联网。参阅[结构及移除测试](tests/test_plugins.py)和[路径测试](tests/test_plugin_paths.py)。

模板中仅在解压后存在的链接，以行内代码展示完整 Markdown 链接语法。构建时去掉这一对反引号，按 LF 计算生成内容的 SHA-256，并在归档前检查链接目标。普通文件名和命令仍保留为行内代码。

## 本地验收与目录

在仓库根目录执行。仅在可信源码副本中运行。[验收模块](acceptance.py)只管理本地状态，不能安装或发布组件。

```sh
python -IB docs/public/distribution/build.py preflight video-depth-pose
python -IB docs/public/distribution/build.py status video-depth-pose
python -IB docs/public/distribution/build.py audit video-depth-pose
python -IB docs/public/distribution/build.py audit --record
python -IB docs/public/distribution/build.py catalog
```

- `preflight` 列出条件。视频组件另可同时指定 `--depth-model` 和 `--pose-model`，需要原音时加 `--keep-audio`。只读取指定配置、权重文件信息及解释器的包元数据。没有路径时不探测模型。
- `status` 和 `audit` 不带 ID 检查全仓。按锁定输入重建预期 ZIP、摘要和报告，逐字节核对三件产物。未构建、缺件、损坏及来源异常分别显示。全仓审计有缺项会返回非零。受限项独立显示，不能作为有效候选。源码检查请用 `check`，它无需预先生成 ZIP。
- 只有显式 `audit --record` 会追加已完成的结构检查记录，其他通过情况需有对应证据。受限组件仅在有专门审计规则时可登记。记录不会改动包内 `verification` 或构建报告。
- `record <ID> <阶段> <结果> --evidence <编号>` 用于人工登记已有证据。阶段可选 `simulation`、`host`、`manualReview`、`licenseReview`，结果为 `passed`、`failed` 或 `pending`。编号使用小写字母开头、2 至 48 位的小写字母、数字和连字符。证据正文另存，避免记录客户信息和本机路径。
- 记录追加到 `work/distribution/validations/`，按组件、版本、修订、来源提交、配方摘要及 ZIP 摘要精确匹配。没有 ZIP 的专项审计按来源和配方匹配。每阶段显示最近结论，原记录保留。修改记录会导致核对失败。它们是本地自述，不提供签名或发布授权。
- `catalog` 生成 `work/distribution/catalog/index.json` 和 `INDEX.md`。历史修订单列，不会替换当前项。再次生成前核对已有目录内容，有人工改动时停止。目录是快照，新增记录后重新生成。

[兼容基线](tests/baseline-c3.json)固定 1.2.0 时代的版本、来源、路径、文件数量及三件产物摘要。详见[回归测试](tests/test_baseline.py)和[验收测试](tests/test_acceptance.py)。

## 视频技能

[适配规则](profiles/video_tool.py)只在构建时从审核过的提交抽取转换核心，匹配原文摘要和代码段后组装两个受保护的命令行入口、技能说明和依赖文件。源文件漂移时停下复核。构建规则 1.3.0 为此项登记运行条件、外部资源、环境检查、离线策略、空目录输出和验收范围。只单独构建。权重、素材与运行缓存均不进包。详见[试样与使用条件](../skills/video-depth-pose.md)。

## 新增单项的说明和验收

[大画面制作与交付预检 v0.1.3-r1](recipes/large-format-preflight/v0.1.3-r1.json) 使用[格式 3](RELEASE.md)，以构建规则 1.9.0 单独构建。差异表的五个尺寸和差值列均带 (mm)，须重新验证 SK-M09。仅供内部验收。正式授权、人工审核和对外发布均未完成。

历史修订[大画面制作与交付预检 v0.1.2-r1](recipes/large-format-preflight/v0.1.2-r1.json)、[历史版本 v0.1.1-r1](recipes/large-format-preflight/v0.1.1-r1.json) 与[历史版本 v0.1.0-r1](recipes/large-format-preflight/v0.1.0-r1.json) 使用包格式 2、构建规则 1.4.0，限单独构建。`guideSections` 指定锁定源码说明中需要保留的二级标题，构建时只提取这些使用章节，并将入口路径改为包内路径。标题缺失、重复或为空时停止。不要直接编辑旧配方或改写归档输入文件。

构建规则 1.4.0 与 1.9.0 的单项在 `test-plans/components/<id>.json` 登记专项步骤，保留原宿主类型和风险分级。用 `test-plan large-format-preflight` 核对[本项计划](test-plans/components/large-format-preflight.json)，用 `version-check large-format-preflight` 核对历史产物。工具补丁不改变旧包的构建规则。

## 登记与升级

1. 登记稳定 ID、规则、来源提交及包格式。新项目先设为 `blocked`，用 `hold` 说明原因，不配置 `inputs`。保持 `publish: false`，本工具无发布和安装命令。
2. 明确 `runtime`、必需与可选依赖、`permissions`、`licenseFiles`。兼容字段 `dependencies` 与 `requiredDependencies` 保持一致。宿主和人工验收未完成时 `verification` 保持待验证。
3. 逐个审核 `inputs` 中的文件路径与 Git 原始字节的 SHA-256。只有指定提交中的文件可进入 Git 构建。源码压缩包使用相同的摘要核对，不会自动拉取依赖。专业包另按 `templates` 中的摘要检查本地说明和练习模板，模板统一按 LF 计算。
4. 候选条目填写 `preview`、版本、正整数 `revision`、`notice` 与 `changes`。内容或来源变化时复核该组件与引用它的合集，增修订号或升版本。已经存在的异内容同名包会阻止写入。
5. 在可信的完整源码副本中运行下方命令。[兼容性测试](tests/test_compatibility.py)使用升级前记录的候选包摘要。新增组件应增加对应的正反例，既有基准不得随意重算。

```sh
python -X utf8 -IB -m unittest discover -s docs/public/distribution/tests
```

摘要不匹配时先核对源码提交、模板与换行。新格式的包用新版本或修订号保存，勿覆盖历史产物。
