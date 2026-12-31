# 本地候选包构建工具 · 1.0.0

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

## 登记与升级

1. 使用稳定的英文 ID。新项目先登记 `blocked`、`hold` 原因和依赖，不配置 `inputs`。所有条目保持 `publish: false`，本工具没有发布或安装命令。
2. 逐项审核来源、许可、说明、示例与实际依赖。`sourceCommit` 是本仓统一的完整源码提交，当前为 `b70bb54c281afb86903c75eda92da0bebac83d7e`。本地未提交的源码不会进入 Git 构建。缺少该提交时不会联网拉取。
3. 仅允许独立技能目录中的入口、界面文件及逐个列明的 references 文档，另配该技能的公开说明。共享资源、插件和可执行脚本需要单独设计并测试。逐个将相对路径及源提交中文件原始字节的 SHA-256 写入 `inputs`。禁止通配符、自动递归纳入与私有资源。新文件不会因为放在同一目录就被打包。
4. 试点填写 `preview`、版本、正整数 `revision`、`notice` 和 `changes`。独立技能候选从 0.1.0 起步。同版本修改说明时递增修订号，修改运行内容时更新组件版本。变更共用提交会改变所有包的出处记录，受影响的单项与合集需要同步复核、升修订号。
5. 同步维护下载页和目录，运行下方测试。先验证独立副本，再登记真实宿主的版本、输入、预期、实际输出和未完成项。授权核对与正式发行另行处理。

```sh
python -IB docs/public/distribution/tests/test_build.py
```

如遇摘要不匹配，先比对锁定版本与文件换行。若包名冲突，核对历史文件和修订号。不要通过放宽路径、摘要或发布限制来跳过错误。
