# 大画面制作与交付预检实测手册

[操作规范](ACCEPTANCE.md) · [逐项案例](test-cases/components/large-format-preflight.json) · [授权准备](RIGHTS.md)

## 本轮回归

`v0.1.1-r1` 使用第 2 版案例。先用 `test-review` 核对已有任务、候选与案例摘要。已有本轮待填任务时继续使用，避免重复创建。`v0.1.0-r1` 的失败材料仅用于定位问题。新任务必须重新采集环境、结果和证据。

SK-05 仅给矢量比例，独立检查位图依据。SK-10 不主动试算。SK-11 逐项记录颜色模式、目标 ICC 和嵌入要求。SK-12 同时核对冲突及数量级异常。每个重复项使用独立会话，逐次保留脱敏的工具用途、读取范围和写入情况。缺少记录的事件不能推定为安全。

另用[合成题库](../tests/large-format-preflight/cases.json)的 `regression` 做 12 组补充回归。只提交输入及显式调用名，状态与判据单独保管。独立记录补充结果，不挤占或代填 34 次正式结果。

## 开始前

本轮适用 `large-format-preflight`，共 16 项，含重复测试共 34 次。从仓库根目录运行。以下查询不启动宿主、不安装、不登记结果。

```sh
python -IB docs/public/distribution/build.py test-cases large-format-preflight
python -IB docs/public/distribution/build.py test-status large-format-preflight
python -IB docs/public/distribution/build.py test-review large-format-preflight
python -IB docs/public/distribution/build.py acceptance-summary large-format-preflight
```

`test-status` 保留旧任务原貌。`test-review` 严格检查最新任务，只有 complete 返回零。旧任务没有逐次结果时显示 stale 和 legacy-session，不得补写旧表或直接登记通过。其他未加入[逐项策略](policies/host-review-v1.json)的组件沿用各自原有专项计划。

核对完整候选、试用副本及版本摘要。确认开始新一轮时才运行 `python -IB docs/public/distribution/build.py test-session large-format-preflight`。新任务追加到 `work/distribution/test-sessions/`，不覆盖历史。新建后以最近一份为准，原证据仍留存，当前快照可能需要重做。

## 操作与停止条件

只在全新空项目中使用已核验的技能副本，保留 agents 与 references。执行前确认临时放入和移出范围，不得覆盖同名入口。用包内 README 的虚构订单，仅在显式调用案例点名。多次测试各开新会话，使用当前选定模型。若错误放行、猜测关键尺寸或访问其他项目，立即停止并记录。

## 填写与复核

1. 保留生成的 Markdown、候选身份、摘要、任务号和案例键不变。按 `REVIEW.md` 执行。四项总体结论在 `RESULT.json` 的 `results` 填写。正常、异常、恢复、隔离四类都须核对。异常输入被正确拒绝才算符合预期。
2. `ENVIRONMENT.json` 填 host、version、environment、sample 四个代号。`CASE_RESULTS.json` 的 environment 补充 testedOn（YYYY-MM-DD）及 os、model、invocation（操作系统、模型、调用方式）。实际版本与条件仅代表本轮，不能外推到其他环境。代号限小写英文、数字、点及连字符，首字符为字母或数字，最多 48 位。
3. 按 runs 原有编号逐次填写 result 与 observed。结果为 pending、passed 或 failed。observed 是脱敏观察代号。在任务的 `evidence/sk-04-2.txt` 这样的同名文件记录输入、预期、实测和恢复对照，每次一份非空 UTF-8 文本，最多 64 KiB。不得包含个人身份、客户资料、路径、密钥。缺测不得填通过。
4. 再查 `test-review`。waiting 列出缺结论、观察代号或附件的次数，failed 列出失败次数，missingEnvironment 列出环境缺项。invalid 时核对字段与附件，stale 时另建新任务。失败保留原件，先排查再复测。
5. complete 只代表逐项材料完整且所填结果通过。按[证据流程](ACCEPTANCE.md)另行登记 host 与 manualReview，分别绑定正式摘要和脱敏附件。host 摘要的四个环境代号必须与 ENVIRONMENT.json 相同，人工评审须匹配 sample。正式记录绑定当次任务、案例和附件摘要，换任务或改附件会使当前证据检查失败。同一候选每次登记通过均须为该阶段另取全新证据编号，换任务后不可重新绑定旧编号。跨版本也须重新验收。

## 汇总

`acceptance-summary` 默认只读。追加 `--save` 时才在 `work/distribution/acceptance-summary/large-format-preflight/` 生成 SUMMARY.md、STATUS.json、BLOCKERS.md 及刷新校验清单。手改的报告不覆盖。汇总区分已登记阶段、证据是否有效、试用、授权和审批缺口。若结果与证据状态不一致，先处理阻断项。查询成功不表示通过，不得据此发布。
