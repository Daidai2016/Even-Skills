# 限制性授权与正式包核验 · 1.9.1

[分发工具](README.md) · [授权复核](RIGHTS.md) · [专项验收](ACCEPTANCE.md) · [发布策略](contracts/release-policy-v1.json) · [审批字段](contracts/release-approval-v1.json)

本仓已登记 [v0.1.3-r1](recipes/large-format-preflight/v0.1.3-r1.json) 正式分发候选。仅供内部验收。正式授权、人工审核和对外发布均未完成。稳定和回退指针仍为空。所有命令离线运行，`publish` 始终为 `false`，没有上传或安装操作。

## 三种状态与同一份 ZIP

| 状态 | 存放位置 | 能做什么 |
| --- | --- | --- |
| `preview` | 格式 1、2 的原包 | 继续按原规则试用及复建。即使补全本地授权，也不能直接生成正式清单 |
| `release-candidate` | 格式 3 的 `PACKAGE.json` | 用定稿的声明和条款构建，全程验收这份原包。包内 `verification` 仅记录构建时的初始状态 |
| `release` | 原包外的 `release-manifest.json` | 人工批准有效时可生成本地交付文件。保留原文件名、根目录、ZIP 字节与校验值。公开清单不代表已上架 |

历史交付继续使用[冻结的校验器](legacy/verify_delivery.py)，其字节属于旧交付清单。格式 3 的内部交付使用[第 2 版五件套清单](contracts/delivery-v2.json)和[当前校验器](verify_delivery.py)，与最终交付的三件文件分开。历史复建按原提交和配方核对 ZIP、报告和校验文件，条款到期影响送审和交付，不改变旧包。

## 当前候选与后续修订

本仓仅为 `large-format-preflight` 开放 `personal-projects`，限独立原创单项。暂缓项、合集、第三方、受管来源和未列名组件不能使用此路径。继续使用第 2 版组件清单，新版本或修订使用独立配方和新的来源登记。禁止覆盖旧配方。

1. 保留原有入口、内容白名单、独立专项计划及风险字段。设 `packageFormat=3`、`buildRules=1.9.0`、`status=release-candidate`、`licenseStatus=restricted`、`publish=false`。`licenseFiles` 依次为 `LICENSE.txt`、`NOTICE.txt`。`notice` 写定稿来源说明，核对 README 和示例，不留待核表述。
2. 新配方的 `release` 对象只含 `policy`（`original-restricted`）、`model`、`contractSHA256`、`termsVersion`（三段数字）、`termsSHA256`、`noticeSHA256`、`validUntil`（日期或 `perpetual`）、`author`、`attribution`。模型与[授权范围规范](contracts/rights-profile-v1.json)一致。两份公开文本放在本工具目录的 `licenses/<组件 ID>/<条款版本>/`，默认按 `sourceCommit` 读取并逐字节校验。不要把私有底稿放在这里。
3. `LICENSE.txt` 注明条款版本、模型标识和期限，各值使用完整标识并以空格或换行分隔，逐项描述适用人群、用途、例外和另行许可方式。其字节必须与本地授权证据 `TERMS.md` 相同。`NOTICE.txt` 含与来源登记完全一致的作者及署名说明。人工逐字核对 AI 辅助、第三方材料、依赖及不随包提供的资源。工具不能判定文本的法律效力。
4. 来源清单同步列出两份文件，保留顺序为 `THIRD_PARTY.md`、`LICENSE.txt`、`NOTICE.txt`。包根另含 `README.md`、`CHANGELOG.md`、`PACKAGE.json`、`checksums.sha256` 和组件入口及允许的配套文件。校验器比对声明的输入与包内文件，检查技能参考文件是否齐全、脚本离线练习是否为空。私有证明、审批表和真机附件不入包。
5. 在独立修订上重新完成[构建、整套交付和试用](GOVERNANCE.md)、[专项任务](HOST_TESTING.md)、人工质量及授权证据核对。结构、宿主、人工和授权审核均须通过，脚本还须通过模拟验收。SK-M09 须在新修订上实测单位显示，不能用静态测试替代宿主结论。

## 独立声明的来源

本候选的组件入口和配套说明仍锁定 `2ed3373`。该提交不含新条款，配方显式设置 `releaseDocuments=recipe-sha256`，单独锁定 [LICENSE.txt](licenses/large-format-preflight/1.0.0/LICENSE.txt) 与 [NOTICE.txt](licenses/large-format-preflight/1.0.0/NOTICE.txt)。构建和复建按固定路径逐字节核对两份文件。未使用该模式的旧配方仍从指定提交读取，不会用工作区文件替代。请保留旧版目录，修改正文需更换条款版本并新建修订。

正式授权阶段还须在完整克隆中一次读取同一 HEAD 下的配方与两份声明，逐字节核对摘要。配方须保留工具生成的原始格式。缺失、未提交或内容不符时禁止通过。`restricted` 描述随包文本的使用限制，`perpetual` 是候选条款拟采用的生效后期限，均不代表已正式授权。复核编号 `r4` 的六项用途保持 `pending`，正式授权前须另行确认期限、署名、来源和发行权限，不能沿用历史决定。

## 双重核对

- 默认 `strict` 及 `rights-check`、`license-check`、常规验收汇总继续显示全部限制。`scope-verified` 仅说明授权范围材料一致。
- 发行方的权属、人工贡献、AI 条件、外部材料、署名、源码、文档、整包发布八项均须确认，来源审核和发行方再分发依据也须确认。要求条款原件、独立依据、来源及结论记录，逐项核对有效期。
- 仅显式指定 `original-restricted` 时，按允许模型逐项核对使用者的六项限制。公开声明和本机依据必须都是六项 `restricted`，保留两套共 12 条 `strictBlockers`。任何额外阻断、缺项、禁止、笼统确认或过期均不能通过。使用者转发原件、改版和整包仍须另行许可。
- 通过 `licenseReview` 仅完成对应验收阶段。`ready-for-approval` 才可以创建空白审批表。来源、快照、验收记录、试用及交付文件每次都重新核对。

## 操作顺序

从仓库根目录执行。下列命令为分步示例，遇到阻断先停止。第一条检查若只缺快照，核对材料后再创建快照。当前候选缺少正式授权及完整验收，第一步会阻断。

```powershell
$tool = 'docs/public/distribution/build.py'
$component = 'large-format-preflight'
$policy = 'original-restricted'
python -IB $tool release-check $component --policy $policy
python -IB $tool snapshot $component --policy $policy
python -IB $tool snapshot-check $component --policy $policy
python -IB $tool release-check $component --policy $policy
python -IB $tool approval-init $component --policy $policy
```

输出根目录为 `work/distribution/`。`release-approvals/<组件 ID>/<快照 ID>/APPROVAL.json` 初始为 `pending`，所有确认项为假。不要提交。不得修改 `basis`、`channel`、`schemaVersion` 和 `publish`。审批人先核实确切的 ZIP、条款与声明、发放渠道、权限、真机和人工证据。仅在本人明确决定后手工填写。

- 同意时设 `decision` 为 `approved`，填写脱敏的 `reviewerRef`（`reviewer-` 后接 4 至 24 个小写字母或数字）、`decidedOn` 和有限期的 `expiresOn`。日期用 `YYYY-MM-DD`，审批日在快照日与当前 UTC 日期之间，截止日不得超过条款期限。逐项确认六个 `confirmations` 为布尔真。
- 拒绝或撤销时填 `rejected` 或 `revoked`、审批编号及日期，清空截止日为 `null`，所有确认项恢复为假。未完成、拒绝、撤销、过期、字段异常均停止交付。新快照必须重新审批。工具不验证签字人身份，审批目录需由负责人单独保管并留存历史。
- 修改条款、声明或包内容须建立新修订。审批绑定仓库、组件、来源提交、版本、修订、配方、原包、交付清单、证据、策略和最新快照。新证据、未完成任务、撤回或本地文件变化都会阻断旧审批。

```powershell
python -IB $tool approval-check $component --policy $policy
python -IB $tool release-manifest $component --policy $policy
python -IB $tool release-manifest $component --policy $policy --save
python -IB $tool release-verify $component --policy $policy
```

默认只读。`--save` 仅在新目录 `releases/<组件 ID>/v<版本>-r<修订>/` 写入原 ZIP、原 `.sha256` 和精简的公开清单，已有目录停止。`release-verify` 再查实时审批与三份文件，拒绝多余文件。清单仅列公开身份、条款、入口、有效期、渠道和摘要。不得附带本机审批目录、截图或交付预演目录。对外操作仍需单独决定。

## 收件人核验

从可信渠道独立取得当前验证脚本和公开清单 SHA-256。在三份文件所在目录执行，替换占位路径、文件名和摘要。

```powershell
python -IB <验证脚本路径>/verify_delivery.py <原包文件名>.zip --checksum <同名校验文件>.sha256
python -IB <验证脚本路径>/verify_delivery.py <原包文件名>.zip --manifest release-manifest.json --manifest-sha256 <可信清单摘要>
```

第一步核对完整性，第二步还核对清单与包身份、条款和期限。哈希无法证明作者身份。离线副本无法感知之后的撤销，使用前仍需核对原仓库最新公告。

[专项回归](tests/test_restricted_release.py)仅在临时工作区使用合成记录，覆盖旧包隔离、限制项、证据变化、审批失效、原包交付和清单篡改。
