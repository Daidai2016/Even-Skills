"""Readiness is a review queue. No state grants permission to publish."""
from datetime import datetime, timezone
import re

import acceptance as acc
import candidate as kit
import standards
import host_review
from local_output import identifier, read_json

POLICY = read_json(kit.HERE / "policies" / "readiness-v1.json")
PROOF = ("host", "manualReview", "licenseReview")
ERRORS = (ValueError, KeyError, OSError, TypeError, AttributeError, RecursionError)


def required(item):
    profile = item.get("profile", "collection" if "members" in item else kit.profiles.DEFAULT)
    required_stages = list(acc.STAGES)
    optional = profile in ("standard-skill", "professional-skill")
    kit.require(POLICY["publish"] is False and POLICY["schemaVersion"] == 1
                and POLICY["simulation"][profile] is (not optional)
                and POLICY["required"] == ["structure", *PROOF]
                and set(POLICY["summary"]) == set(PROOF), "验收策略不完整")
    if optional:
        required_stages.remove("simulation")
    return required_stages


def withdrawn(stem, digest):
    kit.safe_name(stem)
    marker = kit.local(kit.OUT / "withdrawn" / (stem + ".json"))
    if not marker.exists():
        return False
    kit.require(read_json(marker) == dict(zipSHA256=digest, withdrawn=True), "撤回标记异常")
    return True


def proof_data(identity, record, requirements):
    stage = record["stage"]
    kit.require(stage in PROOF and record["result"] == "passed" and identity["zipSHA256"],
                "仅接受当前包已通过的专项验收")
    root = acc.directory(identity)
    source = kit.local(root / "proof" / identifier(record["evidence"]))
    summary = read_json(source / "summary.json", 4096)
    kit.require(set(summary) == set(POLICY["summary"][stage]) and summary, "摘要字段不完整")
    for value in summary.values():
        kit.require(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,47}", value)
                    and value not in ("pending", "unknown", "failed"), "只允许已确认的脱敏短编号")
    if "reviewBinding" in record and stage in ("host", "manualReview"):
        environment = record["reviewBinding"]["environment"]
        fields = environment if stage == "host" else ("sample",)
        kit.require(all(summary[k] == environment[k] for k in fields), "证据与验收环境不符")
    attachments = {}
    paths = list(source.iterdir())
    kit.require(2 <= len(paths) <= 9, "需提供 1 至 8 个脱敏文本附件")
    for path in paths:
        if path.name == "summary.json":
            continue
        kit.require(re.fullmatch(r"[a-z][a-z0-9-]{0,31}\.txt", path.name)
                    and kit.local(path).is_file() and path.stat().st_size <= 65536, "附件异常")
        kit.safe_name(path.name)
        data = path.read_bytes()
        kit.require(kit.text_ok(data).strip(), "附件为空")
        attachments[path.name] = kit.sha(data)
    return kit.encode(dict(record, schemaVersion=1, summary=summary, attachments=attachments,
                           policySHA256=kit.sha(kit.encode(POLICY)), requirementsSHA256=requirements))


def evidence(row, stage, record_sha):
    kit.require(row["state"] == "current" and not row["withdrawn"], "没有有效候选")
    identity = row["identity"]
    record = acc.latest_records(identity)[stage]
    kit.require(record["recordSHA256"] == record_sha, "验收记录已更新，请重新核对")
    if host_review.enrolled(row["id"]):
        _, entries = kit.load()
        kit.require(record.get("reviewBinding") == host_review.link(entries, row, stage), "验收依据不符")
    raw = proof_data(identity, record, row["requirementsSHA256"])
    folder = kit.local(acc.directory(identity) / "evidence")
    folder.mkdir(parents=True, exist_ok=True)
    path = kit.local(folder / (kit.sha(raw) + ".json"))
    with path.open("xb") as out:
        out.write(raw)
    return path


def has_proof(identity, record, requirements):
    raw = proof_data(identity, record, requirements)
    path = kit.local(acc.directory(identity) / "evidence" / (kit.sha(raw) + ".json"))
    return path.is_file() and path.stat().st_size == len(raw) and path.read_bytes() == raw


def review(row, item, members, entries=None):
    identity = row["identity"]
    state = row["state"]
    row.update(readiness="blocked", blockers=[], required=[], withdrawn=False, latest={})
    issues = row["blockers"]
    if state == "blocked":
        issues.append("hold")
        return
    if state not in ("missing", "current"):
        issues.append(state)
        return
    row["required"] = required(item)
    row["requirementsSHA256"] = kit.sha(kit.encode(dict(
        recipe=item, members=[m["identity"] for m in members])))
    row["withdrawn"] = withdrawn(row["file"][:-4], identity["zipSHA256"])
    if row["withdrawn"]:
        issues.append("withdrawn")
        return
    if state == "missing":
        row.update(readiness="buildable")
        issues.append("missing")
        return
    latest = acc.latest_records(identity)
    row["latest"] = {stage: obj["recordSHA256"] for stage, obj in latest.items()}
    for stage in acc.STAGES:
        record = latest.get(stage)
        if record:
            when = datetime.strptime(record["testedAt"], "%Y-%m-%dT%H:%M:%S.%fZ")
            if when > datetime.now(timezone.utc).replace(tzinfo=None):
                issues.append(stage + "-future")
                continue
        if record and record["result"] == "failed":
            issues.append(stage + "-failed")
        elif stage in row["required"] and (not record or record["result"] != "passed"):
            issues.append(stage + "-pending")
        elif stage in PROOF:
            try:
                if host_review.enrolled(row["id"]):
                    kit.require(record.get("reviewBinding") == host_review.link(entries, row, stage),
                                "验收任务或授权依据已改变")
                valid = has_proof(identity, record, row["requirementsSHA256"])
            except ERRORS:
                valid = False
            if not valid:
                issues.append(stage + "-evidence")
    for member in members:
        if member["readiness"] != "ready-for-review":
            issues.append("member-" + member["id"])
    if not issues:
        row["readiness"] = "ready-for-review"
    elif any(i.endswith(("-failed", "-evidence", "-future")) for i in issues):
        row["readiness"] = "review-required"
    elif "structure-pending" in issues:
        row["readiness"] = "verified"
    elif "simulation-pending" in issues or "host-pending" in issues:
        row["readiness"] = "testing"
    else:
        row["readiness"] = "review-required"


def collect(commit, entries, key=None):
    if key and key not in entries:
        from registration import location
        proposal = read_json(location(key) / "component.json")
        kit.require(proposal["id"] == key and proposal["status"] == "draft"
                    and proposal["publish"] is False, "未知草稿")
        return [dict(id=key, readiness="draft", state="draft", publish=False, blockers=["unregistered"])]
    wanted = [key] if key else list(entries)
    selected = {name: item for name, item in entries.items()
                if name in wanted or (key and name in entries[key].get("members", []))}
    done = {}
    for row in acc.collect(commit, selected):
        name = row["id"]
        item = entries[name]
        try:
            assessment = standards.risk(entries, name)
            row["risk"] = assessment["risk"]
            review(row, item, [done[k] for k in item.get("members", [])], entries)
            if assessment["restricted"] and not item.get("hold"):
                row.update(readiness="blocked", blockers=["restricted"], state="blocked")
        except ERRORS:
            row.update(readiness="blocked", blockers=["invalid-record-or-policy"], state="invalid")
        done[name] = row
    return [done[name] for name in wanted]
