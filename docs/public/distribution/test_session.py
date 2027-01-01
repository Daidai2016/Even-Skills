"""Prepare manual workspaces. A template never becomes an acceptance record."""
from datetime import datetime, timezone
import re
import secrets

import acceptance
import host_review
import candidate as kit
from local_output import create, identifier, read_json
import readiness
import standards


def new_id():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + secrets.token_hex(4)


def current(root):
    if not root.exists():
        return None
    names = sorted(root.iterdir())
    for path in names:
        kit.require(re.fullmatch(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{8}", path.name)
                    and kit.local(path).is_dir(), "任务目录异常")
    return names[-1] if names else None


def location(row):
    return standards.output("test-sessions", row["id"], kit.sha(kit.encode(row["identity"])))


def binding(row, plan):
    return dict(identity=row["identity"], policySHA256=plan["policySHA256"],
                requirementsSHA256=row["requirementsSHA256"], publish=False)


def forms(row, plan):
    bound = binding(row, plan)
    checks = plan["checks"]
    environment = standards.config("contracts/test-plan-v1")["environment"]
    lines = [f"# {row['id']} · {plan['title']}", "", "仅用授权样例副本。未经确认不得启动宿主或执行脚本。",
             "", "风险 " + plan["risk"], "", "所需阶段 " + "、".join(plan["stages"]), "",
             "完成后填写环境和逐项结果，另行记录真实验收。", ""]
    checklist = ["# 测试步骤", ""] + [f"- [ ] {k}　{v}" for k, v in checks.items()]
    return {"PLAN.md": "\n".join(lines).encode(), "CHECKLIST.md": ("\n".join(checklist) + "\n").encode(),
            "EXPECTED.md": ("# 预期结果\n\n" + "\n\n".join(plan["reviewNotes"][:2]) + "\n").encode(),
            "RECOVERY.md": ("# 恢复与核对\n\n" + checks["recovery"] + "\n").encode(),
            "ENVIRONMENT.json": kit.encode(dict.fromkeys(environment, "pending")),
            "RESULT.json": kit.encode(dict(bound, results=dict.fromkeys(checks, "pending")))}


def start(entries, row):
    plan = standards.plan(entries, row["id"])
    kit.require(not plan["restricted"] and row["state"] == "current" and not row["withdrawn"],
                "需要有效且允许试用的候选")
    task = new_id()
    files = forms(row, plan)
    if host_review.enrolled(row["id"]):
        data = host_review.cases(entries, plan)
        files.update(host_review.forms(data, task))
        result = kit.encode(dict(binding(row, plan), caseSHA256=kit.sha(kit.encode(data)),
                                 task=task, results=dict.fromkeys(plan["checks"], "pending")))
        files["RESULT.json"] = result
    folder = create(location(row) / task, files)
    kit.local(folder / "evidence").mkdir()
    return folder


def status(entries, row):
    plan = standards.plan(entries, row["id"])
    if plan["restricted"] or row["state"] != "current" or row.get("withdrawn"):
        return dict(state="blocked")
    root = location(row)
    path = current(root)
    if path is None:
        return dict(state="missing")
    result = read_json(path / "RESULT.json", 8192)
    # A new policy can change both the required keys and the rendered instructions.
    if result["policySHA256"] != plan["policySHA256"]:
        return dict(state="stale")
    expected = forms(row, plan)
    bound = binding(row, plan)
    detailed = host_review.enrolled(row["id"])
    data = None
    if detailed and "caseSHA256" in result:
        data = host_review.cases(entries, plan)
        bound.update(caseSHA256=kit.sha(kit.encode(data)), task=path.name)
        if result["caseSHA256"] != bound["caseSHA256"] or result["task"] != path.name:
            return dict(state="stale")
        expected.update(host_review.forms(data, path.name))
    elif detailed and ((path / "CASE_RESULTS.json").exists() or (path / "REVIEW.md").exists()):
        return dict(state="stale")
    for name, content in expected.items():
        if name.endswith(".md"):
            f = kit.local(path / name)
            kit.require(f.is_file() and f.stat().st_size == len(content) and f.read_bytes() == content,
                        "验收步骤已改变")
    env = read_json(path / "ENVIRONMENT.json", 4096)
    checks = result["results"]
    spec = standards.config("contracts/test-plan-v1")
    kit.require(isinstance(checks, dict) and checks.keys() == plan["checks"].keys()
                and all(value in spec["results"] for value in checks.values())
                and set(env) == set(spec["environment"])
                and all(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,47}", v) for v in env.values()),
                "验收结果或环境编号无效")
    if kit.encode(result) != kit.encode(dict(bound, results=checks)):
        return dict(state="stale")
    state = "complete"
    if "failed" in checks.values():
        state = "failed"
    elif set(checks.values()) != {"passed"} or any(v in ("pending", "failed", "unknown") for v in env.values()):
        state = "pending"
    if data:
        return host_review.inspect(path, data, env, result, state)
    # Preserve old pending snapshots, but never promote a legacy four-box task.
    if detailed and state == "complete":
        state = "stale"
    return dict(state=state, session=path.name, results=checks,
                digest=kit.sha(kit.encode([env, result])))


def init_proof(row, stage, ref=None):
    kit.require(row["state"] == "current" and not row["withdrawn"] and stage in readiness.PROOF,
                "候选或证据阶段不适用")
    identity = row["identity"]
    records = acceptance.latest_records(identity)
    if ref is None:
        record = records.get(stage)
        kit.require(record and record["result"] == "passed", "请指定新编号或先核实实际验收记录")
        ref = record["evidence"]
    else:
        kit.require(re.fullmatch(r"[a-z][a-z0-9-]{1,47}", ref), "证据编号无效")
    root = acceptance.directory(identity) / "proof" / identifier(ref)
    return create(root, {"summary.json": kit.encode(dict.fromkeys(readiness.POLICY["summary"][stage], "pending"))})


def evidence_status(row):
    if row["state"] != "current" or row.get("withdrawn"):
        return dict(id=row["id"], state="blocked", publish=False)
    stages = {}
    for stage in readiness.PROOF:
        issues = [x for x in row["blockers"] if x.startswith(stage + "-")]
        stages[stage] = issues[0] if issues else "bound"
    return dict(id=row["id"], latest=row["latest"], stages=stages,
                state="complete" if set(stages.values()) == {"bound"} else "incomplete", publish=False)
