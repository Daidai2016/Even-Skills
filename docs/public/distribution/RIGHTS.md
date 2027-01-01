# 预检技能授权核对

[用途登记](provenance/rights.json) · [来源](provenance/components.json) · [填写规则](DEVELOPMENT.md) · [核对清单](templates/rights-review.md)

`original` 表示来源分类。作者、权利归属、公开署名和使用范围须分别查证。不得擅自选择许可证。当前冻结包内仍写授权待核，请勿转发。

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
