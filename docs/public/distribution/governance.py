"""CLI entry points for offline governance. No installation or publication commands."""
import candidate as kit
import acceptance_summary
import host_review
import comparison
import lifecycle
import registration
import rights
import rights_profile
import versions
import provenance
import readiness
import release_check
import release_policy
import release_approval
import release_manifest
import snapshot
import standards
import test_session
import trial

APPROVAL = {"approval-init": "创建空白审批表", "approval-check": "复核人工审批及有效期",
            "release-manifest": "预览公开清单，可本地保存原包三件套", "release-verify": "重验审批与已保存三件套"}
ACTIONS = {
    **APPROVAL,
    "test-cases": "查看逐项真机案例", "test-review": "核对实测任务及附件",
    "acceptance-summary": "汇总候选验收与授权状态，默认只读",
    "sandbox": "建立本地空白实验目录", "lifecycle": "查看开发状态及来源范围",
    "versions": "查询已冻结版本", "version-impact": "核对共享来源与关联合集",
    "version-check": "复建全部登记版本并核对当前指针", "version-draft": "生成本地新增版本提案",
    "rebuild": "按历史版本复建，默认仅内存", "rights": "查看逐用途授权分类与缺口",
    "rights-profile": "只读查看限制性授权范围或示例",
    "rights-profile-check": "核对限制性授权依据，不替代严格检查或发布审批",
    "rights-init": "创建本地授权核对表", "rights-check": "严格核对授权和证据",
    "standards": "核对工具、规范及策略", "risk": "查看风险和限制",
    "test-plan": "显示专项验收步骤", "test-session": "新建待填验收任务",
    "test-status": "查询最近任务状态", "evidence-init": "新建证据摘要模板",
    "evidence-check": "严格核对专项证据", "evidence-status": "查询专项证据缺口",
    "provenance": "列出来源，无 ID 时生成本地报告", "license-check": "检查来源与授权缺口",
    "dependencies": "列出运行和外部依赖", "trial": "在全新目录还原经核对的候选",
    "snapshot": "保存不可覆盖的本地快照", "snapshot-list": "列出历史快照",
    "snapshot-check": "复核当前状态与快照", "compare": "比较快照或归档版本",
    "release-check": "核对人工审批前置条件，不会发布",
}


def register(commands):
    for action, help_text in ACTIONS.items():
        sub = commands.add_parser(action, help=help_text)
        if action != "standards":
            optional = action in ("lifecycle", "versions", "version-check", "rights", "rights-check",
                                  "risk", "test-status", "evidence-status", "provenance",
                                  "license-check", "dependencies", "snapshot-list", "release-check")
            sub.add_argument("id", nargs="?" if optional else None)
        if action in APPROVAL or action in ("release-check", "snapshot", "snapshot-check"):
            sub.add_argument("--policy", choices=("strict", release_policy.POLICY), default="strict")
        if action == "release-manifest":
            sub.add_argument("--save", action="store_true", help="仅新建本地目录，绝不覆盖原件")
        elif action == "sandbox":
            sub.add_argument("--kind", choices=sorted(registration.TYPES))
        elif action == "acceptance-summary":
            sub.add_argument("--save", action="store_true", help="刷新本机汇总文件")
        elif action == "rights-profile":
            sub.add_argument("--example", action="store_true", help="演示模型，不读取本地结论")
        elif action == "rights":
            sub.add_argument("--against", help="与本机另一份授权记录比较，须指定组件")
        elif action == "rebuild":
            sub.add_argument("version")
            sub.add_argument("--save", action="store_true", help="另存至本地 rebuilds 目录")
        elif action == "evidence-init":
            sub.add_argument("stage", choices=readiness.PROOF)
            sub.add_argument("--ref", help="指定新证据编号，缺省使用最新通过记录")
        elif action == "compare":
            sub.add_argument("--from", dest="before", required=True)
            sub.add_argument("--to", dest="after", required=True)
        elif action == "snapshot-check":
            sub.add_argument("--snapshot", help="不指定时核对最近快照")


def show(data, ok=True):
    print(kit.encode(data).decode())
    kit.require(ok, "存在未完成或失效项目，请核对报告")


def execute(args, commit, entries, cli):
    action = args.action
    key = getattr(args, "id", None)
    if action == "sandbox":
        return print("本地实验目录", lifecycle.sandbox(entries, key, args.kind))
    kit.require(key is None or key in entries, "组件未登记")
    keys = [key] if key else list(entries)
    if action == "lifecycle":
        return show([lifecycle.entry(entries, k) for k in keys])
    if action == "versions":
        return show({k: versions.inventory(k) for k in keys})
    if action == "version-impact":
        return show(lifecycle.impact(entries, key))
    if action == "version-check":
        return show([versions.check(entries, k) for k in keys])
    if action == "version-draft":
        return print("本地版本提案", versions.draft(commit, entries, key))
    if action == "rebuild":
        kit.require(not entries[key].get("hold"), "暂缓组件禁止复建")
        name, data, _ = versions.rebuild(key, args.version, args.save)
        return show(dict(name=name, zipSHA256=kit.sha(data), saved=args.save, publish=False))
    if action == "test-cases":
        kit.require(host_review.enrolled(key), "尚无逐项案例，请查看 test-plan")
        return show(host_review.cases(entries, standards.plan(entries, key)))
    if action == "acceptance-summary":
        report = acceptance_summary.summary(commit, entries, key)
        if args.save:
            acceptance_summary.save(report)
        return show(report)
    if action in ("rights-profile", "rights-profile-check"):
        profile = rights_profile.report(entries, key, getattr(args, "example", False))
        return show(profile, action == "rights-profile" or profile["state"] == "scope-verified")
    if action == "rights-init":
        return print("本地授权核对表", rights.init(entries, key))
    if action in ("rights", "rights-check"):
        against = getattr(args, "against", None)
        kit.require(against is None or key, "比较须指定组件")
        rows = [dict(rights.status(entries, k), review=rights.overview(entries, k, against)) for k in keys]
        return show(rows, action == "rights" or not any(row["blockers"] for row in rows))
    if action == "standards":
        return show(standards.check(entries, cli().distribution_commands))
    if action == "risk":
        return show([standards.risk(entries, k) for k in keys])
    if action == "test-plan":
        return show(standards.plan(entries, key))
    if action == "provenance":
        if key:
            return show(provenance.assess(entries, key))
        return print("本地来源报告", provenance.report(entries))
    if action == "dependencies":
        sources = [provenance.entry(entries, k) for k in keys]
        return show([dict(id=s["componentId"], resources=s["externalResources"], **s["dependencies"])
                     for s in sources])
    if action == "license-check":
        results = [provenance.assess(entries, k) for k in keys]
        return show(results, not any(r["blockers"] for r in results))
    if action == "compare":
        return show(comparison.compare(key, args.before, args.after))
    if action == "snapshot-list":
        return show([row for k in keys for row in snapshot.inventory(k)])
    if action in APPROVAL:
        kit.require(args.policy == release_policy.POLICY, "须显式指定原创限制性授权策略")
        if action == "approval-init":
            return print("本地空白审批表", release_approval.init(commit, entries, key))
        if action == "approval-check":
            result = release_approval.check(commit, entries, key)
            return show(result, result["state"] == "approved")
        return show(release_manifest.prepare(commit, entries, key, save=getattr(args, "save", False),
                                             verify=action == "release-verify"))
    if action in ("release-check", "snapshot", "snapshot-check"):
        results, details = release_check.collect(commit, entries, key, args.policy)
        if action == "release-check":
            return show([results[k] for k in keys], all(results[k]["state"] == "ready-for-approval" for k in keys))
        kit.require(key in details, "无法对异常项目建立或校验快照")
        if action == "snapshot":
            return print("本地快照", snapshot.save(details[key]))
        result = snapshot.check(details[key], args.snapshot)
        return show(result, result["state"] == "current")
    if action == "trial":
        selected = {k: i for k, i in entries.items() if k == key or k in entries[key].get("members", [])}
        by_id = {r["id"]: r for r in readiness.collect(commit, selected)}
        return print("仅完成本地文件还原，未启动宿主", trial.start(commit, entries, by_id, key))
    rows = readiness.collect(commit, entries, key)
    if action == "test-review":
        result = acceptance_summary.review(entries, rows[0])
        return show(result, result["state"] == "complete")
    if action == "test-session":
        return print("待填任务", test_session.start(entries, rows[0]))
    if action == "test-status":
        return show([dict(id=r["id"], **test_session.status(entries, r)) for r in rows])
    if action == "evidence-init":
        return print("待填摘要", test_session.init_proof(rows[0], args.stage, args.ref))
    if action in ("evidence-check", "evidence-status"):
        results = [test_session.evidence_status(r) for r in rows]
        return show(results, action == "evidence-status" or all(r["state"] == "complete" for r in results))
    raise ValueError("未知命令")
