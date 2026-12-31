# 组件登记、验收与本地交付预演

[构建工具](README.md) · [登记规范](contracts/distribution-v2.json) · [验收规范](contracts/validation-v1.json) · [交付规范](contracts/delivery-v1.json) · [送审策略](policies/readiness-v1.json)

工具 1.5.0，仅供本地试验，待验证。所有命令在仓库根目录运行。输出位于 `work/distribution/`，不随源码分享。工具不会安装、联网、创建标签或发布。下文命令使用已有组件演示，草稿另用新 ID。

填表与证据准备见[专项验收](ACCEPTANCE.md)。完整交付校验、固定快照与人工审批前检查见[版本复核](GOVERNANCE.md)。

## 本地预演

```sh
python -IB docs/public/distribution/build.py build chinese-lettering
python -IB docs/public/distribution/build.py audit chinese-lettering
python -IB docs/public/distribution/build.py readiness chinese-lettering
python -IB docs/public/distribution/build.py prepare chinese-lettering
python -IB docs/public/distribution/build.py history chinese-lettering
python -IB docs/public/distribution/build.py release-plan
```

- `audit` 检查来源、配方和磁盘产物。仅在需要追加本次结构记录时加 `--record`。`readiness` 和 `history` 省略 ID 可查看所有登记项。查看命令返回成功只代表查询完成，请看具体状态和 `blockers`。
- `prepare` 重新核对 ZIP、校验值和构建报告。允许尚待宿主测试的完整预览，拒绝暂缓、缺件、撤回、验收失败、异常证据或成员失效。合集先逐项构建成员，再运行 `bundle skill-pilots`。photo-story 仍仅随完整视觉插件提供，xianxia-visual-director 继续暂缓。
- 每份预演目录为 `deliveries/<id>/v<version>-r<revision>/`。只含原 ZIP、外部 SHA-256、[独立校验器](verify_delivery.py)、收件说明及 `DELIVERY.json`。清单列出其余四个文件的摘要。禁止转发。重复准备须逐字节一致，冲突时保留原件并停下核对。
- `release-plan` 只刷新 `release-plan/` 内的 `PLAN.md`、`PLAN.json`、`BLOCKERS.md`、`FILES.json` 和生成标记。分别查看版本与变更、送审候选、待办和预计交付文件摘要。已有预演副本与本次预计内容不同会阻断。人工改过的报告不会被覆盖。每次修订、撤回或追加验收后重新生成，历史副本不会自动删除。

### 收件端只读校验

用可信来源的 Python 3.10+ 及校验器，在预演目录执行以下命令之一。先独立核实校验器本身和来源。保留 ZIP 原文件名，将占位符换成实际值。

```sh
python -IB verify_delivery.py "<stem>.zip" --checksum "<stem>.sha256"
python -IB verify_delivery.py "<stem>.zip" --sha256 "<独立取得的64位小写十六进制摘要>"
```

只用标准库，内存检查，既不解压到磁盘也不执行包内代码。检查外部摘要、固定 ZIP 布局、条目上限、重复或危险路径、内部逐文件校验、入口、版本、修订号与合集成员。只允许已登记的两个插件清单使用特定隐藏路径。校验器只接受本工具的预览格式。随包校验值可发现损坏，不能证明作者身份、运行安全或许可。持有可信源码时另用 `verify` 按锁定来源重建比对。

## 新组件草稿

```sh
python -IB docs/public/distribution/build.py init standard-skill demo-item
python -IB docs/public/distribution/build.py inspect demo-item
python -IB docs/public/distribution/build.py readiness demo-item
```

[类型说明](scaffolds/types.json)包括 `standard-skill`、`professional-skill`、`workflow-skill`、`video-tool`、`plugin`。`init` 仅新建 `drafts/demo-item/`。ID 用小写字母、数字和单连字符，最长 64 字符。草稿未登记、禁止构建，不改清单或实际入口。[说明模板](scaffolds/documents.json)覆盖用途、依赖、练习、变更、第三方来源、验收。涉及脚本或插件时另有风险、预期结果与恢复说明。

技能草稿的入口固定为该技能的 `SKILL.md`。插件草稿先以 `README.md` 作核查入口，实际插件清单仍须单独审核。

在本地 `component.json` 填写 `entry`、`sources`、依赖、权限、操作影响和许可文件。`inspect` 需要本地 Git，固定读取 HEAD 中显式列出的同组件文本文件，最多 64 项、合计 8 MiB。不会扫描工作区、跟随链接或读取未提交修改。技能路径限 `AI_Skills/<id>/` 和对应公开说明。插件仅检查 `plugins/<id>/` 下的普通文件。新增隐藏清单须另行审核白名单。

检查结果写入草稿的 `inspection/registration-preview.json` 和 `inspection/INSPECTION.md`。复核提交、摘要、缺件、文本风险、外部引用、链接、依赖和写入提示。内容检查仅作静态提示，无法证明无风险。缺件也会生成报告。拒绝越界路径，不把可疑正文写进报告。

登记仍按[清单维护步骤](README.md)人工审核。先补齐专属规则、[交付场景和练习](templates/delivery.json)及正反例。清单保持 V2，1.0.0 至 1.3.0 既有配方不迁移。[C4 基准](tests/baseline-c4.json)锁定文件表、版本、来源及三项产物。新普通 standard-skill 可选择格式 2 与 `buildRules` 1.4.0，须按 1.2.0 风险字段完整填写，限单独构建。新类型模板不会自动开放打包权限。

## 验收证据

| 查询状态 | 含义与处理 |
| --- | --- |
| `draft` | 未登记，按 ID 查草稿 |
| `blocked` | 受限、撤回、产物异常或记录无效，先查原因 |
| `buildable` | 能从来源重建，磁盘尚无产物 |
| `verified` | 当前文件完整，尚待记录结构检查 |
| `testing` | 待模拟或宿主测试 |
| `review-required` | 尚缺评审、有效证据或成员，或存在失败项 |
| `ready-for-review` | 当前条件齐备，可交人工复核，发布仍关闭 |

每项均需结构、宿主、人工和授权验收。仅普通技能和专业技能可省略模拟，其余类型及合集须独立通过模拟。合集还要求所有当前成员各自满足条件。最新失败记录会阻断，模拟和静态检查均无法替代真机与人工确认。

1. 只记录实际完成的检查。`record <id> <stage> <result> --evidence <ref>` 沿用原命令。阶段为 `simulation`、`host`、`manualReview` 或 `licenseReview`，结果为 `passed`、`failed` 或 `pending`。编号用字母开头的 2 至 48 位小写英文、数字、单连字符，每次另取编号。不得以连字符结尾、使用连续连字符或 Windows 保留名。禁止使用个人信息、路径或凭据。
2. 运行 `readiness <id>` 查看 `identity` 和 `latest`。在 `validations/<id>/` 下按 `latest` 对应阶段的记录摘要找到以该摘要结尾的 JSON，核对身份与时间。在这份记录所在目录新建 `proof/<ref>/`。仅在专项验收确实通过后准备摘要和附件。
3. `summary.json` 为对象，字段见下表。值为脱敏的样本编号、版本或结论代号，使用 1 至 48 位小写字母、数字、点或连字符，以字母或数字开头。另放 1 至 8 份脱敏 UTF-8 文本附件，如 `result.txt`，每份最多 64 KiB。正文只记必要条件、预期、实测和依据，勿放原始素材、环境转储或私人记录。

| 阶段 | 摘要字段 | 附件核对重点 |
| --- | --- | --- |
| `host` | host, version, environment, sample, expected, observed, recovery | 宿主与依赖版本、代表性副本、预期和实际结果、异常恢复 |
| `manualReview` | scope, sample, criteria, conclusion | 人工复核范围、样本、标准、差异和结论 |
| `licenseReview` | origin, license, scope, redistribution, conclusion | 来源、许可依据、使用边界、再分发范围和结论 |

4. 运行 `evidence <id> <stage> --record <latest中该阶段的摘要>`。工具只追加本地 `evidence/` 快照，绑定最新记录、时间、版本、来源、配方、ZIP、策略、依赖与附件摘要。旧记录仍可查看，单独的通过标记无法满足上述三项要求。摘要或附件变化、缺失、后续失败或条件变化时需重新核实。工具不鉴定证明材料真伪。
5. 本地历史以清单和内容为准。`history` 区分 `current`、`superseded`（同版本旧修订）、`earlier-version`、`unregistered`、`missing`、`invalid-checksum`、`failed`、`withdrawn` 及受限或无效项。未登记文件不显示任意本机名称。需撤回时经确认新建 `withdrawn/<stem>.json`，仅写 `{"withdrawn":true,"zipSHA256":"对应ZIP的实际摘要"}`。撤回标记有误也会阻断当前预演。历史文件及以前生成的交付副本留在原处，使用前重新核对。
