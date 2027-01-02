"""Per-run host checks for explicitly enrolled candidates. Never starts a host."""
from datetime import date
import re

import candidate as kit
from local_output import read_json
import standards


def enrolled(key):
    registered = key in standards.registry("policies/host-review-v1")
    kit.safe_name(key)
    path = kit.local(kit.HERE / "test-cases" / "components" / (key + ".json"))
    kit.require(registered == path.is_file(), "逐项策略与案例文件不匹配")
    return registered


def cases(entries, plan):
    key = plan["id"]
    rule = standards.registry("policies/host-review-v1")[key]
    data = standards.config("test-cases/components/" + key)
    profile = rule["profile"]
    kit.require(not plan["restricted"] and data["publish"] is False and data["id"] == key
                and profile == entries[key]["profile"] == data["profile"]
                and type(data["version"]) is int and data["version"] > 0
                and data["precondition"].strip() and data["forbidden"].strip(), "案例身份无效")
    prefix, fields = {"standard-skill": ("SK", ["os", "model", "invocation"]),
                      "illustrator": ("AI", ["os", "canvas", "units", "language"])}[profile]
    items = data["cases"]
    kit.require(data["environment"] == fields and len(items) == rule["caseCount"]
                and {c["check"] for c in items} == set(plan["checks"]), "案例覆盖不足")
    for i, case in enumerate(items, 1):
        kit.require(case["id"] == f"{prefix}-{i:02d}" and case["steps"].strip()
                    and case["expected"].strip() and type(case["runs"]) is int
                    and 1 <= case["runs"] <= 10, "案例编号、步骤或次数无效")
    kit.require(sum(c["runs"] for c in items) == rule["runCount"], "验收次数不匹配")
    return data


def runs(data):
    return {f'{c["id"].lower()}-{i}': c["check"]
            for c in data["cases"] for i in range(1, c["runs"] + 1)}


def template(data):
    return dict(schemaVersion=1, caseSHA256=kit.sha(kit.encode(data)),
                environment=dict.fromkeys(["testedOn", *data["environment"]], "pending"),
                runs={k: dict(result="pending", observed="pending") for k in runs(data)})


def forms(data, task):
    form = template(data)
    form["task"] = task
    guide = kit.text_ok(kit.local(kit.HERE / "templates" / "host-review.md").read_bytes()).replace("\r\n", "\n").strip()
    lines = [guide, "", data["precondition"], data["forbidden"], ""]
    for c in data["cases"]:
        lines.extend([f'## {c["id"]} · {c["check"]} · {c["runs"]} 次', "",
                      c["steps"], "", "预期为 " + c["expected"], ""])
    return {"CASE_RESULTS.json": kit.encode(form), "REVIEW.md": "\n".join(lines).encode()}


def token(value):
    kit.require(isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,47}", value),
                "实测信息须使用脱敏短编号")
    return value not in ("pending", "unknown", "failed")


def inspect(path, data, env, result, state):
    form = read_json(path / "CASE_RESULTS.json")
    expected = template(data)
    if form["caseSHA256"] != expected["caseSHA256"] or form["task"] != path.name:
        return dict(state="stale")
    info = form["environment"]
    items = form["runs"]
    kit.require(set(form) == set(expected) | {"task"} and form["schemaVersion"] == 1
                and info.keys() == expected["environment"].keys()
                and items.keys() == expected["runs"].keys(), "实测字段或次数不完整")
    if info["testedOn"] != "pending":
        day = date.fromisoformat(info["testedOn"])
        kit.require(day.isoformat() == info["testedOn"] and day <= date.today(), "实测日期无效")
    pending = [k for k, v in {**env, **info}.items() if not token(v)]
    hashes, failed, waiting = {}, [], []
    for name, entry in items.items():
        outcome = entry["result"]
        kit.require(set(entry) == {"result", "observed"} and outcome in ("passed", "pending", "failed"),
                    "实测结论无效")
        observed = token(entry["observed"])
        if outcome == "failed":
            failed.append(name)
        if outcome == "pending" or not observed:
            waiting.append(name)
            continue
        note = kit.local(path / "evidence" / (name + ".txt"))
        if not note.exists():
            waiting.append(name)
            continue
        kit.require(note.is_file() and 0 < note.stat().st_size <= 65536, "案例实测附件无效")
        raw = note.read_bytes()
        kit.require(kit.text_ok(raw).strip().lower() not in ("", "pending", "unknown", "failed"),
                    "案例实测附件为占位符")
        hashes[name] = kit.sha(raw)
    if failed or state == "failed":
        state = "failed"
    elif waiting or pending:
        state = "pending"
    return dict(state=state, session=path.name, results=result["results"], environment=env,
                caseSHA256=expected["caseSHA256"], missingEnvironment=pending,
                failed=failed, waiting=waiting, runs=len(items),
                digest=kit.sha(kit.encode([env, result, form, hashes])))


def link(entries, row, stage):
    """Bind the formal record to the reviewed task or to the actual rights evidence."""
    import rights
    import test_session
    key = row["id"]
    kit.require(row["state"] == "current" and not row["withdrawn"], "候选不可用")
    if stage == "licenseReview":
        if entries[key].get("packageFormat") == 3:
            import release_policy
            return release_policy.assess(entries, key)
        report = rights.status(entries, key)
        kit.require(not report["blockers"] and report["summary"]["evidence"], "授权核对尚未完成")
        return report["summary"]
    checked = test_session.status(entries, row)
    kit.require(checked["state"] == "complete" and "caseSHA256" in checked, "逐项真机验收尚未完成")
    return {k: checked[k] for k in ("session", "digest", "environment", "caseSHA256")}
