# 专项验收与证据填写

[构建工具](README.md) · [证据摘要字段](REHEARSAL.md) · [来源、交付与版本](GOVERNANCE.md) · [风险规则](policies/risk-v1.json) · [验收要求](policies/acceptance-v2.json)

工具 1.9.1，待验证，仅供本地使用。以下命令在仓库根目录执行，输出均在 `work/distribution/` 内。用完整候选和授权样例副本，禁止使用客户文件。工具不安装依赖、不调用宿主、不执行包内代码。

SK-M09 须在新修订上实测单位显示，不能用静态测试替代宿主结论。 参见[正式包审批前置条件](RELEASE.md)。

原创候选 `large-format-preflight` 另须按[逐项手册](HOST_TESTING.md)填写新任务并核对[授权依据](RIGHTS.md)。下方通用流程保留给原有组件。

## 核对授权边界

独立原创单项可按[限制性授权说明](RIGHTS.md)分别核对发布方和使用者。仅有 `scope-verified` 时，不得将 `licenseReview` 填为通过。已登记的条款或依据变化会影响授权摘要，应重新核对证据和快照。历史授权、真机验收和人工审核相互独立，不能用一个阶段的结果代替另一阶段。

## 先确定验收范围

```sh
python -IB docs/public/distribution/build.py standards
python -IB docs/public/distribution/build.py risk
python -IB docs/public/distribution/build.py test-plan chinese-lettering
```

`standards` 检查命令、清单、专项模板及来源记录是否对应，成功只表示规范一致。`risk` 可追加 ID。风险和许可分别判断。新组件缺少风险记录、专项模板或来源登记时先补登记，不能直接送审。

| 等级 | 检查内容 |
| --- | --- |
| low | 核对正常使用、异常输入与恢复 |
| medium | 另查作用范围、同名冲突和未选对象保护 |
| high | 另用可丢弃副本验证宿主异常、写入失败或依赖缺失时的恢复结果 |
| critical | 仅限静态审阅，禁止独立试用和交付 |

合集取成员最高等级，另查组合后的冲突和恢复。暂缓项即使风险等级较低，也不能创建试用或宿主验收任务。

普通技能先查显式调用与资料引用。专业技能用独立工程副本。视频转换须自备可用的本地模型和授权短片，不下载或运行模型。插件检查同名入口、依赖和移除恢复。照片故事化只随完整视觉插件，仙侠组件暂缓。

## 创建一次验收任务

```sh
python -IB docs/public/distribution/build.py build chinese-lettering
python -IB docs/public/distribution/build.py audit chinese-lettering
python -IB docs/public/distribution/build.py test-session chinese-lettering
python -IB docs/public/distribution/build.py test-status chinese-lettering
```

每次 `test-session` 都创建新任务，不复用旧表。只在需要重新开始时创建。任务位于 `test-sessions/<id>/<身份摘要>/<任务号>/`。`test-status` 读取当前身份下的最近任务，省略 ID 时列出全部登记项。已撤回、受限或无完整候选时不可启动。

1. 阅读 `PLAN.md`、`CHECKLIST.md`、`EXPECTED.md` 和 `RECOVERY.md`。保留这些生成文件原样。按清单逐项核对，结果写入 JSON。启动软件、安装或运行脚本前另行确认。
2. 在 `ENVIRONMENT.json` 填宿主代号、版本、环境及样例编号。各值使用 1 至 48 位小写字母、数字、点或连字符，首字符为字母或数字。示例编号可用 `lab-a`、`sample-01`。不填用户、路径、设备序列号或密钥。
3. 只改 `RESULT.json` 的 `results`，逐项填写 `pending`、`passed` 或 `failed`。只记录真实结论。不要改身份、来源、策略或摘要。任务目录的 `evidence/` 可放脱敏工作笔记，通用任务不会自动收集或提交这些材料，逐项任务会校验同名文本附件的摘要。
4. `pending` 表示未完成，`failed` 阻断审批。`stale` 表示身份或策略已变化，重新生成任务并按差异复验。`complete` 只说明这份表填完且项目通过，仍要分别登记验收结论并绑定证据。

## 绑定真实证据

```sh
python -IB docs/public/distribution/build.py evidence-init chinese-lettering host --ref host-run-01
python -IB docs/public/distribution/build.py evidence-status chinese-lettering
python -IB docs/public/distribution/build.py evidence-check chinese-lettering
```

`evidence-init` 支持 `host`、`manualReview`、`licenseReview`。`--ref` 指定全新脱敏编号，不指定时使用该阶段最新通过记录的编号。命令仅创建 `validations/<id>/<身份摘要>/proof/<编号>/summary.json`，空值均为 `pending`，已有目录保留原件并停止。按[摘要规范](REHEARSAL.md)补全字段，再放入 1 至 8 份脱敏的 UTF-8 文本附件。

使用原有 `record` 命令按实际情况登记同一编号。通过后从 `readiness <id>` 取 `latest` 内该阶段的摘要，执行 `evidence <id> <阶段> --record <记录摘要>`。`audit <id> --record` 仅追加本次结构检查。模拟、真实宿主、人工和许可分别核实，任何模板或自动测试都不能代替人工结论。

`evidence-status` 只查询。`evidence-check` 在三项证据不全、附件改变或最新记录失效时返回非零。重做时保留历史记录，另取编号并重新核实。证据绑定后仍须检查整套交付和快照。
