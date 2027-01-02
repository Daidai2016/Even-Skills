# 预检技能授权核对

[格式 3 与限制性授权审批](RELEASE.md)仅适用于明确选择该策略的独立原创单项。下文默认严格检查保持不变。

[用途登记](provenance/rights.json) · [来源](provenance/components.json) · [填写规则](DEVELOPMENT.md) · [核对清单](templates/rights-review.md)

`original` 表示来源分类。作者、权利归属、公开署名和使用范围须分别查证。不得擅自选择许可证。[v0.1.3-r1 候选条款](RELEASE.md)尚未生效。复核编号 r4 的六项用途全部待核，请勿转发。

逐项核对技能正文、入口配置、参考规则、文档与合成订单。第三方生产规范另核来源。图片、字体、客户订单和供应商规格由使用者自行取得，不随技能授权。

| 用途 | 需确认的问题 |
| --- | --- |
| code | 可以使用哪些实现、入口及依赖 |
| documentation | 说明、参考资料和示例是否允许复用 |
| commercialUse | 商业项目是否允许使用，有哪些限制 |
| sourceRedistribution | 能否转交源码，须保留哪些署名 |
| modifiedRedistribution | 修改后能否继续分享，有哪些条件 |
| packageRedistribution | 整包是否允许转发，所有成员是否适用 |

## 核对顺序

1. 从仓库根目录执行 `python -IB docs/public/distribution/build.py rights large-format-preflight`。review 中的 differences 列出本机和公开用途不一致项。missing 表示没有本地依据。pending、restricted、prohibited 任一项均不能通过严格核对，不能从一项授权推断另一项。
2. 明确形成授权记录后，先复核允许公开的摘要，再按[逐用途规则](DEVELOPMENT.md)运行 `rights-init`。该操作仅创建本地核对表和提示清单，不填结论。不将协议、联系人、客户数据、本机路径或原件提交到仓库。
3. 有效期以本机当日核对，到期日当天仍在期限内。剩余 0 至 30 天提示 due-soon，超期显示 expired。unspecified 表示缺少可用日期，不能据此认定永久有效。撤回或出现限制立即停用原结论，更新用途限制并增加 reviewRef，保留旧记录。
4. 当复核编号已升至 r2 且本机保留 r1 时，执行 `python -IB docs/public/distribution/build.py rights large-format-preflight --against r1`。只比较用途、来源、配方、依据摘要和期限的变化，不展示私有文件名或笔记。比较结果仅供定位差异，不验证旧依据效力。
5. 分别核对 `rights-check` 与 `license-check`。本组件的 licenseReview 通过记录必须关联已核实的授权依据，并另行绑定脱敏评审证据。授权依据改变后重新复核。合集要逐个核对成员。
6. packageDeclaration 单列冻结包内状态。即使外部材料齐全，needsNewRevision 为 true 时仍须另建修订并重新验收，禁止直接改旧包。ready-for-approval 仅表示可提交人工审批。发布始终关闭。

## 限制性授权模型

**以下仅是拟议用途的演示，当前不授予使用、商用或转发许可。** 当前候选已附带限制性条款文本，尚未启用正式授权档案，六项用途均待核。工具只在已有独立原创单项上展示适配的模型，不对开发目录、合集、暂缓项、受管来源或第三方组件自动套用。

### 从仓库根目录只读核对

```sh
python -IB docs/public/distribution/build.py rights-profile large-format-preflight --example
python -IB docs/public/distribution/build.py rights-profile large-format-preflight
python -IB docs/public/distribution/build.py rights-profile-check large-format-preflight
```

第一条展示 `personal-projects` 的拟议使用条件。第二条查询登记状态。第三条检查限制性依据是否完整，当前应返回非零退出码。三条命令均不写记录、不启动宿主，也不改变包或发布状态。

个人可在自接的设计项目中使用技能，向客户交付设计成果和该项目的预检报告。不可由此推断客户可以取得技能目录、配置或可复用模板。内部培训和改编文档须保留署名及来源，公开转载另议。允许文档培训不代表允许团队运行技能。

| 使用场景 | 模型怎样区分 |
| --- | --- |
| 使用与修改 | 免费个人使用，允许本人修改自用。团队共用需另获许可 |
| 文档 | 随包阅读、内部培训、改编、公开转载和转交可复用模板分别判断 |
| 商业交付 | 分别判断接单、交付作品和项目报告。单独收费代检、提供在线服务、集成收费软件均需另获许可 |
| 分享 | 建议分享原仓库链接。转交原件、修改版、整包、镜像或收入合集均须另获许可 |

`allowed` 只表示在该模型和对应场景内允许。`credit-and-source` 要求保留署名与来源。`separate-permission` 表示一般许可不涵盖这一用途。联用其他工具时分别适用各自条件，任一组件都不能扩大另一组件的许可。不得用一份项目报告替代对工具、素材或客户数据的授权。

### 读懂检查结果

| 返回状态 | 含义 |
| --- | --- |
| `example-only` | 只展示模型，不验证声明或本机依据 |
| `not-configured` | 没有登记限制条款。保持原流程，不根据组件名称推定许可 |
| `blocked` | 发布方依据或本地复核未满足条件，查看 `blockers` 和 `localState` |
| `scope-verified` | 结构、条款摘要、用途、期限和本机依据一致，仅完成受限范围核对 |

不适用的组件、规范摘要异常、未知字段或模型错配会直接报错。`strictBlockers` 保留原有的严格阻断项。`scope-verified` 不代表通过 `licenseReview`、取得稳定版本、允许发布或允许用户转交压缩包。当前严格流程仍要求六项用途全部确认。即使完成范围核对，冻结包仍写待核时也须另建修订并重新验收，禁止原地替换声明。

### 后续登记接口

本节供将来取得明确授权后使用。示例命令不会创建以下字段。公开记录不得附带真实身份材料、私有协议、客户信息或本机路径。

1. 先按[来源与交付规则](GOVERNANCE.md)复核完整配方、来源提交、实际作者及公开署名。`reviewStatus` 和 `redistribution` 必须有明确依据，待核、受限或禁止均不能作为发布方有权提供文件的证明。不得为通过检查而将用户的转发限制填成全面许可。
2. 采用本版模型时，保留原有用途记录结构，增加复核编号，在对应行可选地加入 `profile`。它只接受下表的五个字段。所有六类用途均有特定边界，必须逐项核实为 `restricted`。任一类别仍待核、全面禁止或完全放开时，此模型不适用，不得强行映射。未配置 `profile` 的旧记录按原规则处理。
3. 在新的本地复核目录中，`rights-init` 只生成空表。核对人从实际依据独立填写 `REVIEW.json` 的 `profile`、六项用途、日期、说明和附件摘要。`evidence/TERMS.md` 必须是与登记摘要一致的条款正文，并另附不同内容的授权依据。原始文件摘要须逐一匹配。空白、常见占位词和只改变空白或编码标记的条款副本不能作为独立依据。扫描件等二进制附件仍按原始摘要核对，内容需人工复核。到期日应与 `expiresOn` 一致，明确长期有效时才可使用 `perpetual` 配合本地 `null`。截止日当天有效，未知期限不能推定永久。
4. 逐条比对实际许可文字、包内声明及使用界面。程序核对一致性，不能判定条款含义、权属真实性或 AI 服务合同是否允许分享。`acceptance-summary` 仅在配置模型后增加对应范围。`rights --against` 可比较本地复核版本，报告不列附件名或笔记正文。变更或撤回时停止沿用旧记录，增加复核编号，复核所有关联结论。

| 字段 | 约束 |
| --- | --- |
| `model` | 本组件适用 `personal-projects`。模型不允许跨类型替换 |
| `contractSHA256` | [模型规范](contracts/rights-profile-v1.json)按工具规范化 JSON 编码的摘要，可从示例查看。模型有变须复核版本 |
| `termsSHA256` | 实际条款正文原始字节的 SHA-256，小写十六进制，不按示例生成 |
| `validUntil` | `YYYY-MM-DD` 或有明确依据的 `perpetual` |
| `issuer` | 按下表逐项记录发布方核对状态，八项都须有确认依据 |

| 核对范围 | 字段及所需依据 |
| --- | --- |
| 权属及实际贡献 | `ownership` 核对任职、委托及合作安排。`humanContribution` 核对人工选择、设计、实现与修订 |
| AI 与外部内容 | `aiTerms` 核对 AI 辅助范围、账号及服务条件。`thirdPartyMaterials` 核对外部材料、引用及许可或不涉及的依据 |
| 署名 | `attribution` 确认对外署名形式，与来源说明及随附文字一致。不得从仓库账号自动推断 |
| 发布方可提供的内容 | `sourcePublication`、`documentationPublication`、`packagePublication` 逐项确认原仓库能否提供源码、说明及整包 |

发布方各字段沿用 `pending`、`confirmed`、`restricted`、`prohibited`，仅 `confirmed` 满足要求。依据与仓库、组件、来源提交、配方、复核编号和条款绑定。旧依据、附件缺失、摘要不符或已过期时停止范围核对。发布开关始终关闭。
