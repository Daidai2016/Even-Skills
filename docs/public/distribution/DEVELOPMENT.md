# 组件开发、历史版本与授权核对

[构建工具](README.md) · [生命周期](registry/lifecycle.json) · [版本索引](registry/versions.json) · [用途分类](provenance/rights.json) · [专项验收](ACCEPTANCE.md)

以下示例在本仓根目录运行。先用 `lifecycle` 区分开发状态和接入范围，用 `version-impact` 查复用关系。开发、验收、授权、稳定版推荐和安装各自决定，任何命令都不会切换入口或上传文件。

## 从空白实验开始

```sh
python -IB docs/public/distribution/build.py lifecycle
python -IB docs/public/distribution/build.py version-impact chinese-lettering
python -IB docs/public/distribution/build.py sandbox sample-component --kind standard-skill
python -IB docs/public/distribution/build.py sandbox chinese-lettering
```

两条 `sandbox` 命令分别示范新组件和现有组件。输出固定在 `work/component-tests/<id>/`，包含空的 `candidate/`、`cases/`、`CHANGELOG.md`、使用说明和 `ISOLATION.json`。同名目录已有内容时停止。实验只放必要副本和脱敏用例，不复制凭据、个人资料、原工程或真实授权凭证。实验结束保留原件和记录，手动决定后续版本。暂缓项与合集不建开发副本。

- 新技能优先在实验目录验证。需共享脱敏实验时可按 `experiments/skills/<id>/` 单独评审。转为独立技能时再审查 `AI_Skills/<id>/` 和公开说明。登记分发不自动加入插件、受管目录或默认入口。
- `promote-creative-workflow` 与工作流插件共用文件。视觉插件也使用共享参考和照片技法，必须分别核对。`photo-story` 只作插件内来源核对，`xianxia-visual-director` 继续暂缓。

`experimental` 表示实验范围，`independent` 表示可独立维护，`managed-source` 表示需保护的现有来源，`collection` 表示合集。保护范围取保守值，不用它推断本机实际安装清单。开发状态按事实人工登记为 experimental、developing、candidate、validated、stable、deprecated 或 retired。实验范围以及实验、开发中、弃用、退役状态均不能进入审批。审批前还会复核版本索引中的 ZIP、校验文件和报告摘要。待核授权不会因技术验证通过而改变。

## 旧版复建与新增修订

```sh
python -IB docs/public/distribution/build.py versions chinese-lettering
python -IB docs/public/distribution/build.py version-check
python -IB docs/public/distribution/build.py rebuild chinese-lettering v0.1.0-r1
python -IB docs/public/distribution/build.py rebuild chinese-lettering v0.1.0-r1 --save
```

- `history` 查看本机归档，`versions` 查登记版本。只有经核对的配方才进入 `recipes/<id>/<版本>-r<修订>.json`。保留全部既有记录，禁止重用编号。`candidate` 指当前候选，`stable` 与 `rollback` 为空时没有推荐或回退承诺。推荐与回退必须另经实际验证和人工确认。
- `version-check` 对照当前清单与版本指针，逐版复建并比较 ZIP、校验文件和报告。合集固定成员版本，成员升级后单独评估合集修订，不自动跟随。`rebuild` 默认只在内存运行，`--save` 只写 `work/distribution/rebuilds/<id>/<版本>/`，同名异内容停止。复建不恢复已撤回的分发资格。
- 完整克隆可按锁定提交读取历史输入和匹配摘要的旧模板。离线源码副本须带有相符的文件。缺少对象、模板、适用构建规则或摘要不符时停止，不下载、不执行旧代码。需要时使用对应版本的完整源码副本。
- 新增组件按[草稿流程](REHEARSAL.md)评审，先补齐登记表，新 ID 可用空历史和空指针。升级时先查影响范围，修改副本并完成评审。来源和模板须已经存在于可追溯提交，源码或功能升级新版本，打包变更升修订。更新当前候选清单后，在本仓的完整 Git 克隆中执行 `version-draft chinese-lettering`，在 `work/distribution/version-drafts/` 检查配方和 `PIN.json`。旧编号会被拒绝。
- 人工复核后新增配方、追加版本记录、更新当前指针、来源、授权、风险及变更说明。先登记成员再处理合集。运行 `standards`、`version-check`、`check` 和回归测试。按新版本重新验收，旧证据不得直接搬用。

## 逐用途核对授权

```sh
python -IB docs/public/distribution/build.py rights
python -IB docs/public/distribution/build.py rights-init chinese-lettering
python -IB docs/public/distribution/build.py rights-check chinese-lettering
python -IB docs/public/distribution/build.py license-check chinese-lettering
python -IB docs/public/distribution/build.py release-check chinese-lettering
```

[来源表](provenance/components.json)保存已知作者、来源分类、许可与声明。[用途表](provenance/rights.json)分别记录代码、文档、商用、源码再分发、修改后再分发和整包再分发。`pending` 待核，`confirmed` 有明确依据，`restricted` 有限制，`prohibited` 禁止。严格检查针对全部六种用途，不能据部分许可推断其他用途。当前候选内嵌的待核声明保持原样。

even-blender 保留原 MIT 声明和署名。照片技法的部分 MIT 不覆盖整个插件。视频转换程序、第三方依赖、权重和输入视频应分别核对。

1. 仅公开可核实的来源、范围、限制和非敏感编号。不得将联系人、协议原件、真实项目、凭据或本机路径写入仓库。`work/` 已忽略，仍需自行限制本机访问。
2. `rights-init` 在 `work/distribution/rights-review/<id>/<reviewRef>/` 新建记录，不填日期或结论。填写 `SOURCE_NOTES.md`、`DECISION.md`，将必要的本地凭据放在 `evidence/`。每份不超过 8 MiB，最多 32 份。文件使用简短英文或数字名称，不嵌套目录。
3. 保留 `REVIEW.json` 的 `identity`，逐项填写 `uses`，`reviewedOn` 用 YYYY-MM-DD，`expiresOn` 无期限时留 null。`evidence` 键为文件名，值为文件原始字节的 SHA-256 小写十六进制摘要。不得用空白模板、演示材料或脚本输出替代真实授权。
4. 公开结论和本地证据必须一致。来源、配方、成员、依赖、署名、用途或有效期变化时重新核实，增加 `reviewRef`（如 r2）并新建记录，保留旧依据。先确认公开摘要内容，再为对应记录填写本地表。检查未通过会返回非零退出码。合集中任一成员受限都会阻止整体验收通过。
5. `rights` 仅列出公开摘要和本地检查状态。摘要比对只验证记录一致性，真实权属和许可范围仍需人工判断。通过检查也只可进入[人工审批前复核](GOVERNANCE.md)，不会安装或发布。
