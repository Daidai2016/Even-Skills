"""Evaluate C6 without mutating C5 records, approvals, or release state."""
import json
import struct
import zipfile

import acceptance
import candidate as kit
import delivery
import provenance
import readiness
import release_policy
import snapshot
import standards
import test_session
import trial
import versions
import lifecycle

ERRORS = standards.ERRORS + (struct.error, zipfile.BadZipFile, IndexError, EOFError, RuntimeError, OverflowError)


def evaluate(commit, entries, row, members, policy="strict"):
    key = row["id"]
    item = entries[key]
    version = versions.current(entries, key)
    development = lifecycle.entry(entries, key)
    plan = standards.plan(entries, key)
    blockers = list(row["blockers"])
    blocked = (plan["restricted"] or row["state"] not in ("current", "missing") or row.get("withdrawn")
               or any(i.endswith(("-failed", "-future", "-evidence")) for i in blockers))
    if development["scope"] == "experimental":
        blocked = True
        blockers.append("experimental-scope")
    if not item.get("hold") and development["state"] in ("experimental", "developing", "retired", "deprecated"):
        blocked = True
        blockers.append("development-" + development["state"])
    if plan["restricted"] and "hold" not in blockers:
        blockers.append("restricted")
    receipt, hashes = {}, {}
    package = {}
    files = None
    rehearsal = dict(state="missing")
    if row["state"] == "current" and not blocked:
        candidate = kit.archive(commit, entries, key)
        _, payload, files = candidate
        try:
            versions.verify(candidate, version["history"][version["candidate"]])
        except ERRORS:
            blockers.append("version-artifacts-invalid")
            blocked = True
        kit.require(kit.sha(payload) == row["identity"]["zipSHA256"], "来源变化")
        package = json.loads(files["PACKAGE.json"])
        hashes = {name: kit.sha(data) for name, data in files.items()}
        if delivery.directory(item).exists():
            try:
                receipt = trial.handoff(entries, row)
                rehearsal = trial.status(row, plan, receipt, hashes)
            except ERRORS:
                blocked = True
                blockers.append("trial-invalid" if receipt else "handoff-invalid")
        else:
            blockers.append("handoff-missing")
        if rehearsal["state"] != "verified":
            blockers.append("trial-" + rehearsal["state"])
    try:
        origin = provenance.assess(entries, key, hashes or None)
    except ERRORS:
        origin = dict(source={}, blockers=["provenance-invalid"])
        blocked = True
    if policy == release_policy.POLICY:
        try:
            assessment = release_policy.assess(entries, key, origin, files)
            origin = dict(source=dict(origin["source"], releaseReview=assessment), blockers=[])
        except ERRORS:
            blockers.append("release-policy-invalid")
            blocked = True
    elif item.get("packageFormat") == 3:
        blockers.append("explicit-release-policy-required")
        blocked = True
    blockers.extend(origin["blockers"])
    if any(i.endswith(("-restricted", "-prohibited", "notice-missing", "rights-invalid", "rights-expired")) for i in origin["blockers"]):
        blocked = True
    try:
        session = test_session.status(entries, row)
    except ERRORS:
        session = dict(state="invalid")
        blocked = True
    if session["state"] != "complete":
        blockers.append("session-" + session["state"])
    if session["state"] == "failed":
        blocked = True
    linked = {}
    for member in item.get("members", []):
        result = members[member]
        linked[member] = dict(state=result["state"], snapshot=result["snapshot"], digest=result["digest"])
        if result["state"] != "ready-for-approval":
            blockers.append("member-" + member)
        if result["state"] == "blocked":
            blocked = True
    proofs = {}
    if row["state"] == "current" and not blocked:
        latest = acceptance.latest_records(row["identity"])
        kit.require(row["latest"] == {k: v["recordSHA256"] for k, v in latest.items()}, "验收记录已更新")
        for k in readiness.PROOF:
            if k in latest and latest[k]["result"] == "passed":
                raw = readiness.proof_data(row["identity"], latest[k], row["requirementsSHA256"])
                digest = kit.sha(raw)
                path = kit.local(acceptance.directory(row["identity"]) / "evidence" / (digest + ".json"))
                kit.require(path.is_file() and path.stat().st_size == len(raw)
                            and path.read_bytes() == raw, "证据发生变化")
                proofs[k] = digest
    validation = dict(proofs=proofs, required=row["required"], results=row["validation"], latest=row["latest"],
                      readiness=row["readiness"], policy=plan, session=session, trial=rehearsal, members=linked)
    return dict(identity=row["identity"], files=dict(package=hashes, entry=package.get("entry"),
                delivery=receipt, permissions=item.get("permissions", []), effects=item.get("sideEffects", [])),
                validation=validation, provenance=origin["source"], blockers=list(dict.fromkeys(blockers)),
                change=item.get("changes") or item.get("hold") or "合集成员 " + "、".join(item.get("members", [])),
                blocked=bool(blocked), snapshotAllowed=bool(receipt) and not blocked)


def decision(data, check):
    issues = data["blockers"].copy()
    state = check["state"]
    if state != "current":
        issues.append("snapshot-" + state)
    if data["blocked"] or state == "invalid":
        verdict = "blocked"
    elif state == "stale" or any(x.endswith("-stale") for x in issues):
        verdict = "stale"
    elif issues or data["validation"]["readiness"] != "ready-for-review" or not data["snapshotAllowed"]:
        verdict = "incomplete"
    else:
        verdict = "ready-for-approval"
    return dict(id=data["identity"]["componentId"], state=verdict, blockers=issues, snapshot=check,
                digest=kit.sha(kit.encode(data)), publish=False)


def collect(commit, entries, key=None, policy="strict"):
    kit.require(policy == "strict" or (policy == release_policy.POLICY and key in entries
                and "members" not in entries[key]), "受限策略须指定一个原创单项")
    keys = set(entries) if not key else {key, *entries[key].get("members", [])}
    selected = {k: i for k, i in entries.items() if k in keys}
    results, details = {}, {}
    for row in readiness.collect(commit, selected):
        k = row["id"]
        try:
            data = evaluate(commit, entries, row, results, policy)
            details[k] = data
            try:
                check = snapshot.check(data)
            except ERRORS:
                check = dict(state="invalid")
            results[k] = decision(data, check)
            if policy != "strict":
                review = data["provenance"].get("releaseReview", {})
                results[k].update(policy=policy, strictBlockers=review.get("strictBlockers", data["blockers"]))
        except ERRORS:
            results[k] = dict(id=k, state="blocked", blockers=["invalid-policy-source-session-or-handoff"],
                              snapshot=dict(state="invalid"), digest=None, publish=False)
    return results, details
