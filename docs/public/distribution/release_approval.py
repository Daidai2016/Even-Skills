"""Manual, local decisions. Every consumer checks the newest live snapshot again."""
from datetime import datetime, timezone
import re

import candidate as kit
from local_output import create, read_json
import readiness
import release_check
import release_policy
import rights
import standards


def basis(commit, entries, key):
    results, details = release_check.collect(commit, entries, key, release_policy.POLICY)
    decision = results[key]
    kit.require(decision["state"] == "ready-for-approval" and not decision["blockers"],
                "发布审批前置条件未满足，请查看指定策略的 release-check")
    data = details[key]
    check = data["validation"]
    review = data["provenance"]["releaseReview"]
    kit.require(set(check["proofs"]) == set(readiness.PROOF)
                and all(check["results"][k] == "passed" for k in check["required"])
                and check["trial"]["state"] == "verified" and check["session"]["state"] == "complete"
                and check["session"]["caseSHA256"] and decision["snapshot"]["state"] == "current",
                "缺少专项验收、人工复核、授权证据或交付试用")
    return dict(identity=data["identity"], snapshot=decision["snapshot"]["name"],
                digest=decision["digest"], policy=review["policy"], policySHA256=review["policySHA256"],
                release=review["release"], evidenceSHA256=review["review"]["evidence"],
                deliverySHA256=data["files"]["delivery"]["manifestSHA256"])


def folder(bound):
    return standards.output("release-approvals", bound["identity"]["componentId"], bound["snapshot"])


def template(bound):
    spec = release_policy.contract()[1]
    return dict(schemaVersion=1, publish=False, basis=bound, channel=spec["channel"],
                decision="pending", reviewerRef=None, decidedOn=None, expiresOn=None,
                confirmations=dict.fromkeys(spec["confirmations"], False))


def init(commit, entries, key):
    bound = basis(commit, entries, key)
    return create(folder(bound), {"APPROVAL.json": kit.encode(template(bound))})


def check(commit, entries, key):
    bound = basis(commit, entries, key)
    path = folder(bound)
    kit.require(path.is_dir() and {p.name for p in path.iterdir()} == {"APPROVAL.json"}, "缺少当前快照的唯一审批表")
    form = read_json(path / "APPROVAL.json")
    expected = template(bound)
    spec = release_policy.contract()[1]
    decision = form["decision"]
    kit.require(decision in spec["decisions"], "审批结论无效")
    if decision != "pending":
        ref = form["reviewerRef"]
        kit.require(isinstance(ref, str) and re.fullmatch(r"reviewer-[a-z0-9]{4,24}", ref), "需填写脱敏审批编号")
        today = datetime.now(timezone.utc).date()
        stamp = datetime.strptime(bound["snapshot"][:8], "%Y%m%d").date()
        when = rights.day(form["decidedOn"])
        kit.require(stamp <= when <= today, "审批日期应在快照日期与今天之间")
        expected.update(decision=decision, reviewerRef=ref, decidedOn=when.isoformat())
        if decision == "approved":
            end = rights.day(form["expiresOn"])
            until = bound["release"]["validUntil"]
            kit.require(end >= today and (until == "perpetual" or end <= rights.day(until)),
                        "审批已过期或超出条款有效期")
            expected.update(expiresOn=end.isoformat(), confirmations=dict.fromkeys(spec["confirmations"], True))
    kit.require(kit.encode(form) == kit.encode(expected), "审批绑定、确认项或字段不符")
    return dict(state=decision, basis=bound, expiresOn=form["expiresOn"], publish=False)
