"""Optional, offline review of limited grants. Never a release decision."""
from datetime import date
import re

import candidate as kit
import lifecycle
import standards

# A changed permission matrix needs a new contract and fresh evidence.
CONTRACT = "59211c3a678be1b35611e1fe0eee98b12072244626e056992a32512e5b4bc8de"
TERMS = "TERMS.md"


def contract():
    data = standards.config("contracts/rights-profile-v1")
    kit.require(kit.sha(kit.encode(data)) == CONTRACT, "限制性授权规范已变化，请复核版本与用途")
    return data


def matrix(model):
    spec = contract()
    rule = spec["models"][model]
    result = {}
    for use, actions in spec["uses"].items():
        result[use] = {
            action: ("allowed" if action in rule["allowed"] else
                     "credit-and-source" if action in rule["withCreditAndSource"] else spec["otherwise"])
            for action in actions
        }
    return dict(model=model, channel=spec["channel"], fee=spec["fee"], shareLink=spec["shareLink"],
                permissions=result)


def eligible(entries, key, source):
    spec = contract()
    item = entries[key]
    development = lifecycle.entry(entries, key)
    kit.require(source["origin"] == spec["origin"] and development["scope"] == spec["scope"]
                and development["state"] in ("candidate", "validated", "stable")
                and not item.get("hold") and "members" not in item and item["publish"] is False,
                "限制性授权仅适用于独立原创单项，不能套用于暂缓项、合集或受管来源")
    models = [name for name, rule in spec["models"].items() if rule["component"] == item["profile"]]
    kit.require(len(models) == 1, "该组件类型没有适用的授权模型")
    return models[0]


def validate(profile, uses, states):
    spec = contract()
    fields = {"model", "contractSHA256", "termsSHA256", "validUntil", "issuer"}
    kit.require(isinstance(profile, dict) and set(profile) == fields
                and profile["contractSHA256"] == CONTRACT
                and isinstance(profile["model"], str) and profile["model"] in spec["models"]
                and isinstance(profile["termsSHA256"], str)
                and re.fullmatch("[a-f0-9]{64}", profile["termsSHA256"])
                and isinstance(profile["issuer"], dict) and set(profile["issuer"]) == set(spec["issuerChecks"])
                and all(v in states for v in profile["issuer"].values()), "限制性授权字段或依据无效")
    term = profile["validUntil"]
    if term != "perpetual":
        kit.require(isinstance(term, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", term)
                    and date.fromisoformat(term).isoformat() == term, "须明确授权期限")
    # Neither a blanket confirmation nor a pending/prohibited use can be
    # interpreted as the specific exceptions described by this contract.
    kit.require(uses == dict.fromkeys(spec["uses"], "restricted"), "限制条款与六项用途不一致")


def meaningful(text):
    return text.strip().casefold() not in {
        "", "pending", "unknown", "unverified", "n/a", "tbd", "待核", "待确认", "待填写", "未确认", "未核实"
    }


def evidence_key(name, raw):
    """Compare text independently of BOM, line endings and whitespace, after raw digest verification."""
    if name == TERMS:
        text = kit.text_ok(raw)
    else:
        # Supporting documents may also be binary, e.g. a scanned agreement.
        encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        try:
            text = raw.decode(encoding)
        except UnicodeDecodeError:
            return kit.sha(raw)
    normalized = re.sub(r"\s+", " ", text.strip())
    return kit.sha(normalized.encode("utf8")) if meaningful(normalized) else None


def verify_local(profile, form, evidence):
    kit.require(kit.encode(form["profile"]) == kit.encode(profile), "本地与公开限制条款不一致")
    kit.require(form["uses"] == dict.fromkeys(contract()["uses"], "restricted"), "本地用途不符合限制范围")
    until = profile["validUntil"]
    expected = None if until == "perpetual" else until
    kit.require(form["expiresOn"] == expected, "本地期限与条款不符")
    terms = evidence.get(TERMS)
    kit.require(terms and form["evidence"][TERMS] == profile["termsSHA256"], "条款正文缺失或不一致")
    kit.require(any(value and value != terms for value in evidence.values()), "缺少独立的授权依据")


def assess(entries, key, source, row, state, digest):
    """Check issuer authority independently. Do not remove strict blockers."""
    profile = row["profile"]
    model = eligible(entries, key, source)
    kit.require(profile["model"] == model, "限制性授权模型与组件不符")
    blockers = ["issuer-" + k + "-" + v for k, v in profile["issuer"].items() if v != "confirmed"]
    for field in ("reviewStatus", "redistribution"):
        if source[field] != "confirmed":
            blockers.append("source-" + field + "-" + source[field])
    for field in ("author", "license", "attribution"):
        value = source[field].strip().lower()
        if not meaningful(value) or "待核" in value or "待确认" in value or value.startswith("部分"):
            blockers.append("source-" + field + "-unverified")
    until = profile["validUntil"]
    if until != "perpetual" and date.fromisoformat(until) < date.today():
        blockers.append("terms-expired")
    if state != "reviewed" or not digest:
        blockers.append("evidence-" + state)
    return dict(matrix(model), issuer=profile["issuer"], contractSHA256=CONTRACT,
                termsSHA256=profile["termsSHA256"], validUntil=until,
                state="blocked" if blockers else "scope-verified",
                blockers=blockers, requiresPackageReview=True, publish=False)


def report(entries, key, example=False):
    import provenance
    import rights
    source = provenance.entry(entries, key)
    model = eligible(entries, key, source)
    if example:
        # Intentionally no component identity or pre-filled review results.
        return dict(matrix(model), releaseApproved=False, issuerChecks=contract()["issuerChecks"], contractSHA256=CONTRACT,
                    state="example-only", registered=False, publish=False)
    status = rights.status(entries, key)
    view = status.get("limited", dict(state="not-configured", blockers=["profile-missing"], publish=False))
    return dict(view, registered="limited" in status, id=key, repository=kit.REPOSITORY, sourceCommit=source["sourceCommit"],
                recipeSHA256=source["recipeSHA256"], reviewRef=status["reviewRef"],
                localState=status["localState"], strictBlockers=status["blockers"],
                packageDeclaration=rights.declaration(entries[key]), releaseApproved=False)
