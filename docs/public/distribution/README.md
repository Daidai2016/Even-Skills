# 本地候选包构建工具 · 1.2.0

[下载与试用](../DOWNLOAD.md) · [组件清单](packages.json) · [测试](tests/test_build.py)

在本仓根目录运行。推荐 Python 3.10 或更高版本，只用标准库。Git 克隆还需要本地 Git 和锁定提交的完整对象。解压的源码目录可不安装 Git，但必须包含与清单摘要一致的全部输入。构建、检查和验证均可离线运行。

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

工具仍可读取第一版清单。第二版将 `sourceCommit` 固定到每个组件和合集，顶层值供兼容旧清单使用。发布状态保持关闭。格式 1 复用原来的摘要规则，`PACKAGE.json` 中的 `builderVersion` 保留 1.0.0，以便重建旧包。运行中的工具版本见 `list`。格式 2 的 `builderVersion` 标记产物使用的规则。早期格式 2 条目沿用 1.1.0，新条目明确填写 `buildRules` 为 1.2.0。仅升级工具不会改变旧版 ZIP。合集另列各成员的来源提交。

使用 1.2.0 规则时同时登记 `sourceVersion`、`riskLevel`、`sideEffects`、`sharedDependencies` 和 `conflicts`。这类候选只开放单项构建。`verification` 中的结构、模拟、宿主和人工验收分别留待记录，测试通过不会改写清单或授权发布。

## 两个专业技能

- `build even-blender` 生成独立技能、原始许可、拍摄练习和依赖说明。渲染参考里的工作站命令只适用于配套环境。
- `build promote-creative-workflow` 增加独立的示例项目。示例目录与技能并列，校验操作见包内 `DEPENDENCIES.md`。仅做文字评审无需 Git 或 PowerShell。
- [专项测试](tests/test_professional.py)在具备 Git for Windows 与 Windows PowerShell 时还会在临时项目实测脚本。测试只运行已复核摘要的脚本，子进程采用 RemoteSigned，不改变系统配置。缺少工具时该测试跳过。组织策略阻止脚本时保留限制，并记录未完成项。

## 两种插件

[插件规则](profiles/plugin.py)只允许[照片转绘](profiles/visual_plugin.py)与[创意评审](profiles/workflow_plugin.py)。每项从锁定的 Git 对象组装清单和完整插件文件。无 Git 时要保留隐藏目录和原始源码。插件内 PowerShell 与独立技能包均按 Windows 规则保留 UTF-8 BOM 并输出 CRLF，清单输入摘要仍按 Git 原始 LF 核对。插件外的安装指南、依赖与练习按 `templates` 的摘要校验，`documentation` 指向生成的 `INSTALL.md`。

只允许已登记的 `.codex-plugin/plugin.json`。Markdown 中跨目录的相对引用只能留在当前插件内。视觉资料中指定位置的两条外部阅读链接按完整地址核对，不联网。参阅[结构及移除测试](tests/test_plugins.py)和[路径测试](tests/test_plugin_paths.py)。

模板中仅在解压后存在的链接，以行内代码展示完整 Markdown 链接语法。构建时去掉这一对反引号，按 LF 计算生成内容的 SHA-256，并在归档前检查链接目标。普通文件名和命令仍保留为行内代码。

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
