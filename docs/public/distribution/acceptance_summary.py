"""Read-only acceptance view. Save only a redacted, derived report on request."""
import candidate as kit
import host_review
from local_output import refresh
import readiness
import release_check
import rights
import standards
import test_session


def review(entries, row):
    key = row["id"]
    try:
        session = test_session.status(entries, row)
        detailed = host_review.enrolled(key)
        if detailed and session["state"] == "pending" and "caseSHA256" not in session:
            session = dict(state="stale", reason="legacy-session")
        return dict(id=key, detailed=detailed, publish=False, **session)
    except standards.ERRORS:
        return dict(id=key, state="invalid", publish=False)


def summary(commit, entries, key):
    row = readiness.collect(commit, entries, key)[0]
    verdicts, details = release_check.collect(commit, entries, key)
    decision = verdicts[key]
    checks = details.get(key, {}).get("validation", {})
    session = review(entries, row)
    legal = rights.overview(entries, key)
    blockers = decision["blockers"] + legal["blockers"]
    if session["state"] != "complete":
        blockers.append("test-review-" + session["state"])
    stages = {stage: row["validation"][stage] for stage in row["required"]}
    if "simulation" not in stages and row["required"]:
        stages["simulation"] = "not-required"
    proof = test_session.evidence_status(row)
    return dict(schemaVersion=1, id=key, identity=row["identity"], package=row["state"],
                stages=stages, readiness=row["readiness"], task=session, evidence=proof,
                authorization=legal, trial=checks.get("trial", {}).get("state", "unavailable"),
                snapshot=decision["snapshot"]["state"], approval=decision["state"],
                blockers=list(dict.fromkeys(blockers)), publish=False)


def save(report):
    def lines(table):
        return "\n".join(f"- {k}　{v}" for k, v in table.items())
    key = report["id"]
    legal = report["authorization"]
    body = [f"# {key} · 本地验收汇总", "", "仅供复核，发布关闭。历史结果需重新查询确认。", "",
            "## 验收阶段", "", lines(report["stages"]), "", "## 当前状态", "",
            lines({"候选": report["package"], "任务": report["task"]["state"],
                   "证据": report["evidence"]["state"], "授权核对": legal["localState"],
                   "到期提示": legal["expiry"], "包内声明": legal["packageDeclaration"],
                   "试用": report["trial"], "快照": report["snapshot"], "审批前检查": report["approval"]}),
            "", "## 公开用途结论", "", lines(legal["publicUses"]), ""]
    if "limited" in legal:
        limited = legal["limited"]
        body.extend(["## 限制性授权范围", "", "仅核对使用条件，严格检查和发布审批仍独立执行。", "",
                     lines({"模型": limited["model"], "范围核对": limited["state"],
                            "条款摘要": limited["termsSHA256"]}), ""])
        for use, actions in limited["permissions"].items():
            body.extend(["### " + use, "", lines(actions), ""])
    issues = ["# 待处理事项", ""] + ["- " + x for x in report["blockers"]]
    if "limited" in legal:
        issues.extend("- " + b for b in legal["limited"]["blockers"])
    if legal["needsNewRevision"]:
        issues.append("- 当前候选声明待核或与复核材料不一致，调整声明须另建修订。")
    return refresh(standards.output("acceptance-summary", key),
                   {"STATUS.json": kit.encode(report), "SUMMARY.md": "\n".join(body).encode(),
                    "BLOCKERS.md": ("\n".join(issues) + "\n").encode()})
