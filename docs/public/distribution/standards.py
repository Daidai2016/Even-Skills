"""Offline policy checks. No shared installation or external registry."""
import candidate as kit
from local_output import read_json

LEVELS = ("low", "medium", "high", "critical")
STATES = ("blocked", "incomplete", "stale", "ready-for-approval")
ERRORS = (KeyError, ValueError, TypeError, AttributeError, OSError, RecursionError)
PROFILES = {"photoshop-single", "photoshop-batch", "illustrator", "general-script",
            "standard-skill", "workflow-skill", "professional-skill", "video-tool", "plugin", "collection"}


def config(name, version=1):
    kit.safe_name(name)
    obj = read_json(kit.HERE / (name + ".json"), kit.LIMIT)
    kit.require(type(obj["schemaVersion"]) is int and obj["schemaVersion"] == version, "规范版本不匹配")
    return obj


def registry(name):
    data = config(name)
    kit.require(data["repository"] == kit.REPOSITORY and isinstance(data["entries"], dict), "登记仓库不符")
    return data["entries"]


def risk(entries, key):
    spec = config("contracts/risk-v1")
    kit.require(spec["levels"] == list(LEVELS) and spec["collection"] == "maximum"
                and spec["missing"] == "blocked", "风险规范不完整")
    table = registry("policies/risk-v1")
    kit.require(key in table, "组件缺少风险评估")
    record = table[key]
    item = entries[key]
    profile = item.get("profile", "collection" if "members" in item else kit.profiles.DEFAULT)
    if profile == "photoshop":
        profile = "photoshop-batch" if item.get("hold") else "photoshop-single"
    if profile == "third-party" and item.get("hold"):
        profile = "standard-skill"
    kit.require(set(record) == set(spec["required"]) and record["plan"] == profile in PROFILES
                and isinstance(record["reason"], str) and record["reason"].strip(), "风险说明或规则不符")
    level = record["risk"]
    if "members" in item:
        kit.require(level == "inherit", "合集须继承成员最高风险")
        level = max((risk(entries, k)["risk"] for k in item["members"]), key=LEVELS.index)
    minimum = {"professional-skill": "medium", "workflow-skill": "medium", "illustrator": "medium",
               "plugin": "medium", "video-tool": "high", "photoshop-single": "high",
               "photoshop-batch": "critical"}.get(profile, "low")
    kit.require(level in LEVELS and LEVELS.index(level) >= max(LEVELS.index(minimum),
                LEVELS.index(item.get("riskLevel", "low"))),
                "风险等级低于原始声明")
    return dict(record, risk=level, id=key, restricted=bool(item.get("hold")) or level == "critical")


def plan(entries, key):
    import readiness
    item = entries[key]
    info = risk(entries, key)
    rules = config("policies/acceptance-v2", 2)
    contract = config("contracts/test-plan-v1")
    # New single-component recipes need their own host and recovery checks.
    name = "components/" + key if item.get("buildRules") in ("1.4.0", "1.9.0") else info["plan"]
    template = config("test-plans/" + name)
    kit.require(set(contract["required"]) <= template.keys() and template["profile"] == info["plan"]
                and template["staticOnly"] is (info["plan"] == "photoshop-batch")
                and rules["publish"] is False and rules["stages"] == ["structure", *readiness.PROOF],
                "验收规范与专项模板不匹配")
    level = info["risk"]
    names = ["normal", "failure", "recovery"]
    if level in ("medium", "high"):
        names.append("isolation")
    if level == "high":
        names.append("hostFailure")
    if level == "critical":
        names = ["staticOnly"]
    kit.require(rules["levels"][level] == names, "风险验收项目不完整")
    checks = {k: template[k] if k in template else rules["additional"][k] for k in names if k != "staticOnly"}
    if info["restricted"]:
        checks = {"staticOnly": item.get("hold") or "仅静态审阅，禁止执行"}
    kit.require(all(isinstance(v, str) and v.strip() for v in checks.values()), "专项步骤缺失")
    return dict(**info, title=template["title"], checks=checks, publish=False,
                reviewNotes=[template[k] for k in ("normal", "failure", "recovery")],
                stages=[] if info["restricted"] else readiness.required(item),
                policySHA256=kit.sha(kit.encode([info, rules, contract, template, readiness.POLICY])))


def output(*parts):
    # Allow deep test-session and trial paths on Windows, after validating the local root.
    root = kit.extended(kit.local(kit.OUT))
    for part in parts:
        kit.safe_name(part)
        kit.require("/" not in part, "目录参数无效")
    return kit.local(root.joinpath(*parts))


def check(entries, commands):
    import acceptance
    import host_review
    import provenance
    import lifecycle
    import rights
    import rights_profile
    import versions
    import verify_delivery
    import release_policy
    release_policy.contract()
    dist = config("contracts/distribution-v2", 2)
    validation = config("contracts/validation-v1")
    delivery = config("contracts/delivery-v1")
    formal = config("contracts/delivery-v2", 2)
    kit.require(delivery["status"] == "preview" and kit.encode(formal) == kit.encode(dict(
        delivery, schemaVersion=2, status="release-candidate", zip=dict(delivery["zip"], manifests=[]))),
        "正式交付清单与校验规则不符")
    snap = config("contracts/snapshot-v1")
    kit.require(dist["toolVersion"] == kit.VERSION and set(dist["commands"]) == set(commands)
                and dist["publish"] is delivery["publish"] is snap["publish"] is False
                and validation["stages"] == list(acceptance.STAGES)
                and snap["states"] == list(STATES)
                and delivery["zip"]["maxBytes"] == verify_delivery.MAX_BYTES
                and delivery["zip"]["maxPayload"] == kit.LIMIT
                and dist["packageFormats"] == [1, 2, 3] and dist["builders"][-1] == "1.9.0", "工具和分发规范不一致")
    kit.require(set(rights_profile.contract()["uses"]) == set(rights.USES), "限制性授权用途不完整")
    for name in ("registry/versions", "registry/lifecycle", "provenance/rights",
                 "policies/risk-v1", "provenance/components", "provenance/notices", "provenance/dependencies"):
        kit.require(registry(name).keys() == entries.keys(), "组件登记清单不完整 " + name)
    enrolled = registry("policies/host-review-v1")
    kit.require(enrolled and enrolled.keys() <= entries.keys(), "专项案例登记无效")
    for key, item in entries.items():
        fields = "bundleRequired" if "members" in item else "componentRequired"
        kit.require(set(dist[fields]) <= item.keys() and item["publish"] is False, "组件字段缺失")
        task = plan(entries, key)
        if host_review.enrolled(key):
            host_review.cases(entries, task)
        source = provenance.entry(entries, key)
        row = rights.policy(key, source)
        if "profile" in row:
            model = rights_profile.eligible(entries, key, source)
            kit.require(row["profile"]["model"] == model, "授权模型与组件不匹配")
        lifecycle.entry(entries, key)
        versions.current(entries, key)
    return dict(repository=kit.REPOSITORY, tool=kit.VERSION, components=len(entries),
                standards="passed", publish=False)
