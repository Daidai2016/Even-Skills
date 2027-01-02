"""Review rights per use. Never copy private proof or emit local filenames in reports."""
from datetime import date
import re

import candidate as kit
from local_output import create, identifier, read_json
import standards
import rights_profile

USES = ("code", "documentation", "commercialUse", "sourceRedistribution",
        "modifiedRedistribution", "packageRedistribution")
STATES = ("pending", "confirmed", "restricted", "prohibited")
NOTES = {"SOURCE_NOTES.md": "# 来源核对\n", "DECISION.md": "# 授权结论与限制\n"}


def validate(uses):
    kit.require(isinstance(uses, dict) and set(uses) == set(USES)
                and all(v in STATES for v in uses.values()), "授权用途或结论无效")


def policy(key, source):
    row = standards.registry("provenance/rights")[identifier(key)]
    required = {"origin", "sourceCommit", "recipeSHA256", "scope", "reviewFocus", "reviewRef", "uses"}
    kit.require(set(row) in (required, required | {"profile"})
                and all(row[n] == source[n] for n in ("origin", "sourceCommit", "recipeSHA256"))
                and all(isinstance(row[n], str) and row[n].strip() for n in ("scope", "reviewFocus"))
                and re.fullmatch(r"r[1-9][0-9]{0,8}", row["reviewRef"]), "授权分类与来源不符")
    validate(row["uses"])
    if "profile" in row:
        rights_profile.validate(row["profile"], row["uses"], STATES)
    return row


def identity(entries, key, source, row):
    import provenance
    members = {}
    for name in entries[key].get("members", []):
        part = provenance.entry(entries, name)
        members[name] = kit.sha(kit.encode([part, policy(name, part)]))
    return dict(schemaVersion=1, repository=kit.REPOSITORY, id=key, reviewRef=row["reviewRef"],
                sourceCommit=source["sourceCommit"], recipeSHA256=source["recipeSHA256"],
                basisSHA256=kit.sha(kit.encode([source, row, members])), publish=False)


def folder(key, row):
    return standards.output("rights-review", identifier(key), row["reviewRef"])


def init(entries, key):
    import provenance
    source = provenance.entry(entries, key)
    row = policy(key, source)
    form = dict(identity=identity(entries, key, source, row), reviewedOn=None, expiresOn=None,
                uses=dict.fromkeys(USES, "pending"), evidence={})
    if "profile" in row:
        kit.require(row["profile"]["model"] == rights_profile.eligible(entries, key, source),
                    "授权模型与组件不符")
        form["profile"] = None
    guide = kit.local(kit.HERE / "templates" / "rights-review.md").read_bytes()
    kit.text_ok(guide)
    root = create(folder(key, row), {"REVIEW.json": kit.encode(form), "CHECKLIST.md": guide,
                                    **{k: v.encode() for k, v in NOTES.items()}})
    kit.local(root / "evidence").mkdir()
    return root


def day(value):
    kit.require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
                "复核日期须用 YYYY-MM-DD")
    return date.fromisoformat(value)


def review(root, expected, profile=None):
    if not root.exists():
        return "missing", None, []
    form = read_json(root / "REVIEW.json")
    fields = {"identity", "reviewedOn", "expiresOn", "uses", "evidence"}
    if profile is not None:
        fields.add("profile")
    kit.require(set(form) == fields,
                "授权核对字段无效")
    validate(form["uses"])
    limits = ["local-" + k + "-" + v for k, v in form["uses"].items() if v in ("restricted", "prohibited")]
    if kit.encode(form["identity"]) != kit.encode(expected):
        return "stale", None, limits
    today = date.today()
    if form["expiresOn"] is not None and day(form["expiresOn"]) < today:
        return "expired", None, limits
    if form["reviewedOn"] is None:
        return "pending", None, limits
    kit.require(day(form["reviewedOn"]) <= today, "复核日期不能在未来")
    files = form["evidence"]
    proof = kit.local(root / "evidence")
    kit.require(isinstance(files, dict) and 0 < len(files) <= 32
                and {p.name for p in proof.iterdir()} == set(files), "证据清单不完整")
    evidence = {}
    for name, digest in files.items():
        kit.safe_name(name)
        kit.require("/" not in name and re.fullmatch("[0-9a-f]{64}", digest), "证据引用无效")
        path = kit.local(proof / name)
        kit.require(path.is_file() and 0 < path.stat().st_size <= kit.LIMIT, "授权依据缺失或变化")
        raw = path.read_bytes()
        kit.require(kit.sha(raw) == digest, "授权依据缺失或变化")
        if profile is not None:
            evidence[name] = rights_profile.evidence_key(name, raw)
    if profile is not None:
        rights_profile.verify_local(profile, form, evidence)
    hashes = {}
    for name, title in NOTES.items():
        path = kit.local(root / name)
        kit.require(path.is_file() and 0 < path.stat().st_size <= 65536, "来源或结论缺失")
        raw = path.read_bytes()
        note = raw.decode("utf-8-sig").replace("\r\n", "\n").strip().removeprefix(title.strip()).strip()
        kit.require(note and (profile is None or rights_profile.meaningful(note)), "来源与结论未填写")
        hashes[name] = kit.sha(raw)
    limits.extend("local-" + k + "-pending" for k, v in form["uses"].items() if v == "pending")
    return "reviewed", kit.sha(kit.encode([form, hashes])), limits


def assess(entries, key, source):
    row = policy(key, source)
    expected = identity(entries, key, source, row)
    try:
        state, digest, limits = review(folder(key, row), expected, row.get("profile"))
    except standards.ERRORS:
        state, digest, limits = "invalid", None, []
    issues = ["rights-" + k + "-" + v for k, v in row["uses"].items() if v != "confirmed"]
    issues.extend("rights-" + issue for issue in limits)
    if state != "reviewed":
        issues.append("rights-" + state)
    # Preserve C6 snapshot bytes for unchanged pending declarations. Bind any
    # new claim, restriction, invalid review or completed evidence to the next snapshot.
    active = (source["reviewStatus"] != "pending" or source["redistribution"] != "pending"
              or any(v != "pending" for v in row["uses"].values()) or limits or state not in ("missing", "pending"))
    summary = dict(basis=expected["basisSHA256"], evidence=digest, state=state) if active else None
    result = dict(id=key, **row, localState=state, blockers=issues, summary=summary, publish=False)
    if "profile" in row:
        result["limited"] = rights_profile.assess(entries, key, source, row, state, digest)
    return result


def status(entries, key):
    import provenance
    source = provenance.entry(entries, key)
    result = assess(entries, key, source)
    issues = provenance.assess(entries, key)["blockers"] + result["blockers"]
    for member in entries[key].get("members", []):
        issues.extend(member + "/" + issue for issue in status(entries, member)["blockers"])
    return dict(result, blockers=list(dict.fromkeys(issues)), author=source["author"], license=source["license"],
                attribution=source["attribution"], externalResources=source["externalResources"])


def local_decision(key, ref):
    """Never include local paths, evidence names, note contents or private identifiers."""
    kit.require(re.fullmatch(r"r[1-9][0-9]{0,8}", ref), "复核编号无效")
    root = folder(key, {"reviewRef": ref})
    if not root.exists():
        return None
    form = read_json(root / "REVIEW.json")
    bound = form["identity"]
    kit.require(bound["id"] == key and bound["repository"] == kit.REPOSITORY
                and bound["reviewRef"] == ref and bound["publish"] is False, "授权记录不匹配")
    validate(form["uses"])
    expiry = form["expiresOn"]
    remaining = (day(expiry) - date.today()).days if expiry is not None else None
    return dict(uses=form["uses"], expiresOn=expiry, daysLeft=remaining,
                basis=bound["basisSHA256"], source=bound["sourceCommit"], recipe=bound["recipeSHA256"],
                profile=kit.sha(kit.encode(form.get("profile"))))


def declaration(item):
    if item.get("packageFormat") == 3:
        return "restricted"
    return "pending" if item.get("licenseStatus", "pending") == "pending" else "check-notice"


def overview(entries, key, against=None):
    report = status(entries, key)
    ref = report["reviewRef"]
    changes = {}
    expiry, days, different = None, None, []
    if report["localState"] not in ("invalid", "missing"):
        try:
            local = local_decision(key, ref)
            expiry, days = local["expiresOn"], local["daysLeft"]
            different = [k for k in USES if report["uses"][k] != local["uses"][k]]
            if against is not None:
                prior = local_decision(key, against)
                kit.require(prior and against != ref, "缺少另一份授权记录")
                changes = dict(uses=[k for k in USES if local["uses"][k] != prior["uses"][k]],
                               changed=[k for k in ("basis", "source", "recipe", "expiresOn", "profile")
                                        if local[k] != prior[k]])
        except standards.ERRORS:
            if against is not None:
                raise ValueError("无法比较指定授权记录") from None
            report["localState"] = "invalid"
            report["blockers"].append("rights-invalid")
    elif against is not None:
        raise ValueError("当前授权记录缺失或无效")
    item = entries[key]
    pending = declaration(item) == "pending"
    period = "unspecified" if days is None else "expired" if days < 0 else "due-soon" if days <= 30 else "current"
    result = dict(id=key, reviewRef=ref, publicUses=report["uses"], localState=report["localState"],
                  differences=different, expiresOn=expiry, daysLeft=days, expiry=period,
                  against=against, changes=changes, blockers=report["blockers"],
                  packageDeclaration=declaration(item),
                  needsNewRevision=pending and not report["blockers"], publish=False)
    if "limited" in report:
        result["limited"] = report["limited"]
        if result["limited"]["validUntil"] == "perpetual" and report["localState"] == "reviewed":
            result["expiry"] = "perpetual"
        public = item.get("release", {})
        result["needsNewRevision"] = (pending or any(
            public.get(k) != report["limited"][k] for k in ("model", "termsSHA256", "contractSHA256", "validUntil"))
            or any(public.get(k) != report[k] for k in ("author", "attribution")))
    return result
