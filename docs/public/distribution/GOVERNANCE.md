# 来源、交付与版本复核

[格式 3 与限制性授权审批](RELEASE.md)仅适用于明确选择该策略的独立原创单项。下文默认严格检查保持不变。

[分发工具](README.md) · [专项验收](ACCEPTANCE.md) · [候选与历史](REHEARSAL.md) · [离线校验器](verify_handoff.py)

本工具只提供本地检查。所有条目继续关闭对外发布。使用 Python 3.10+，以下命令从仓库根目录运行。路径以 `work/distribution/` 为本地输出根目录。

## 来源与依赖

先查[逐用途授权与版本登记](DEVELOPMENT.md)。严格检查需核对本地依据和成员限制。旧快照按原工具版本复算，复核结论变化后须重新建立快照。

```sh
python -IB docs/public/distribution/build.py provenance
python -IB docs/public/distribution/build.py provenance chinese-lettering
python -IB docs/public/distribution/build.py dependencies chinese-lettering
python -IB docs/public/distribution/build.py license-check chinese-lettering
```

`provenance` 无 ID 时生成 `compliance/` 内的 `SOURCES.md`、`DEPENDENCIES.md`、`LICENSE_STATUS.json` 和 `BLOCKERS.md`，刷新前检查人工修改。有 ID 时只显示该项。`dependencies` 展示运行条件、必需、可选及共享依赖和外部资源，合集另列成员。`license-check` 发现未核事项返回非零。

[来源记录](provenance/components.json)、[依赖清单](provenance/dependencies.json)及[声明清单](provenance/notices.json)与来源提交和完整配方绑定。配方变化后按事实重新核对。`origin` 可为 original、third-party、mixed 或 unverified。未知来源不可自动推断为自建。署名、部分许可、外部资源和整包的再分发范围逐项检查。审核及再分发字段分别用 pending、confirmed、restricted 或 prohibited。只有依据明确且审核通过才能填写 confirmed。不得上传私人授权凭证。

## 完整交付与隔离试用

先构建当前包。合集先构建并准备每个成员，再用 `bundle` 构建合集。下面的 `prepare` 沿用原有五文件格式，重复执行会核对原件。`trial` 每次新建试用目录。

```sh
python -IB docs/public/distribution/build.py prepare chinese-lettering
python -IB docs/public/distribution/build.py trial chinese-lettering
```

试用工具按可信配方重建并核对交付清单摘要及全部文件，核对 ZIP 后只在 `trials/<id>/<任务号>/package/` 写入与包内一致的已审文件。`sample/`、`output/`、`logs/` 初始为空。`TRIAL.md` 提供人工试用步骤，`RESULT.json` 只记录离线结构检查，`hostTested` 保持 false。入口、依赖和效果仍要按[专项验收](ACCEPTANCE.md)分别核实。不得把脚本、模型或素材混入交付目录。

### 独立收件核对

从可信来源单独获得 `verify_handoff.py` 和本次 `DELIVERY.json` 的 64 位小写 SHA-256。制作者可在已复核的 `RESULT.json` 或快照 `FILES.json` 中查 `manifestSHA256`。不要把校验器放入被检查的五文件目录。收件环境不需要 Git、源码或任何安装版组件。

```sh
python -IB verify_handoff.py "<交付目录>" --sha256 "<独立取得的清单摘要>"
```

只读检查清单、文件集合、摘要、ZIP 内部文件表和组件身份。缺件、额外文件、链接、版本或内容变化应立即停止。校验器不会运行随包脚本。独立校验不证明作者身份、许可、宿主兼容或当前撤回状态，仍需核实来源。单独的 ZIP 可按[原有流程](REHEARSAL.md)复核。

## 快照与差异

```sh
python -IB docs/public/distribution/build.py snapshot chinese-lettering
python -IB docs/public/distribution/build.py snapshot-list chinese-lettering
python -IB docs/public/distribution/build.py snapshot-check chinese-lettering
python -IB docs/public/distribution/build.py compare chinese-lettering --from "<早期快照ID>" --to "<当前快照ID>"
python -IB docs/public/distribution/build.py release-check chinese-lettering
```

`snapshot` 仅对交付完整、无明确阻断的当前候选追加快照。允许记录待办尚未完成的状态。`snapshots/<id>/<快照ID>/` 保存快照索引、文件摘要、验收摘要、来源、变更及阻断项共六个文件，不复制原始证据或资源。目录名含清单摘要。历史文件不覆盖、不自动清理，不具备数字签名效力。

`snapshot-list` 查看各份快照自身完整性。`snapshot-check` 默认比对最近快照，也可用 `--snapshot <快照ID>`。当前状态与快照一致时仍可能有待办。策略、证据、成员、试用结果或交付变化后重新核对，已有结论不会自动转移。

`compare` 接受同一组件的两份快照，或两个 `v版本-r修订` 形式的本地归档标识。例如本地同时保有两个修订时可比较 `compare codex-design-workflows --from v0.1.5-r1 --to v0.1.5-r2`。 比较只读，输出增删文件、内容差异、入口、依赖、权限、风险、许可和交付变化及复验建议。旧 ZIP 缺少的外部信息列为 unavailable，不能推断两版的外部条件相同。

## 审批前检查

`readiness` 沿用原验收阶段的送审条件。`release-check` 再核对来源、风险、许可、专项任务、整套交付、最近试用文件、证据及快照。合集先完成成员检查和快照，再核对合集本身。省略 ID 会检查全部登记项，包含暂缓项。

| 状态 | 处理 |
| --- | --- |
| blocked | 受限、撤回、验收失败、策略或材料异常，先处理阻断原因 |
| incomplete | 缺任务、证据、授权、交付、试用或快照，按 blockers 补齐 |
| stale | 快照或任务已过期，按差异复验并重新生成 |
| ready-for-approval | 具备人工审批条件，发布仍关闭 |

只有所有选中项都满足人工审批前置条件，`release-check` 才返回零。`license-check`、`evidence-check` 和 `snapshot-check` 同样以非零表示检查未通过。查询命令成功只表示读到了状态。没有自动发布、上传、安装、打标签或修改外部配置的功能。

### 维护约定

清单保持 V2，旧版配方继续按原规则构建。新增组件先补风险、专项模板、来源与正反测试。测试中 [C5 基准](tests/baseline-c5.json) 固定旧包及五个交付文件，[公共文件摘要](tests/common-c6.json) 按 UTF-8、LF 核对公共实现。变更公共接口时逐项复核摘要和兼容性，不自动刷新基准。工具运行不需要其他仓库。
