"""Source statements describe scope. No automatic grant of rights."""
import candidate as kit
import rights
from local_output import refresh
from standards import config, registry


def entry(entries, key):
    item = entries[key]
    spec = config("contracts/provenance-v1")
    record = registry("provenance/components")[key]
    deps = registry("provenance/dependencies")[key]
    notices = registry("provenance/notices")[key]
    kit.require(set(record) == set(spec["required"]) and record["componentId"] == key
                and record["sourceCommit"] == item["sourceCommit"]
                and record["recipeSHA256"] == kit.sha(kit.encode(item)), "来源版本或配方已变化")
    kit.require(record["origin"] in spec["origins"]
                and record["reviewStatus"] in spec["states"] and record["redistribution"] in spec["states"]
                and all(isinstance(record[k], str) and record[k].strip()
                        for k in ("license", "author", "attribution"))
                and isinstance(record["externalResources"], list) and record["externalResources"]
                and all(isinstance(s, str) and s.strip() for s in record["externalResources"])
                and set(item.get("externalResources", [])) <= set(record["externalResources"]),
                "来源、署名、许可或外部资源不完整")
    kit.require(deps == dict(runtime=item.get("runtime", []), required=item.get("requiredDependencies", []),
                             optional=item.get("optionalDependencies", []), members=item.get("members", []),
                             shared=item.get("sharedDependencies", [])), "依赖与配方不符")
    retained = ["THIRD_PARTY.md"] + [key + "/" + n for n in item.get("licenseFiles", [])]
    if item.get("packageFormat") == 3:
        retained = ["THIRD_PARTY.md", *item["licenseFiles"]]
    if item.get("hold"):
        retained = []
    if "members" in item:
        retained = [m + "/THIRD_PARTY.md" for m in item["members"]]
    kit.require(record["licenseFiles"] == item.get("licenseFiles", []) and notices["retain"] == retained
                and notices["scope"] and notices["scope"].strip(), "许可声明清单异常")
    return dict(record, dependencies=deps, notices=notices)


def assess(entries, key, contents=None):
    record = entry(entries, key)
    issues = []
    review = rights.assess(entries, key, record)
    if review["summary"]:
        record = dict(record, rights=review["summary"])
        issues.extend(review["blockers"])
    if entries[key].get("hold"):
        issues.append("hold")
    for name in ("redistribution", "reviewStatus"):
        if record[name] != "confirmed":
            issues.append(name + "-" + record[name])
    if record["origin"] == "unverified" or any("待核" in record[k] for k in ("author", "license")):
        issues.append("source-unverified")
    if record["license"].startswith("部分") and record["reviewStatus"] == "confirmed":
        issues.append("source-partial")
    if contents is not None and not set(record["notices"]["retain"]) <= set(contents):
        issues.append("notice-missing")
    for m in entries[key].get("members", []):
        nested = None if contents is None else {n[len(m)+1:] for n in contents if n.startswith(m + "/")}
        issues.extend(m + "/" + i for i in assess(entries, m, nested)["blockers"])
    return dict(id=key, source=record, blockers=issues, publish=False)


def report(entries):
    rows = [assess(entries, k) for k in entries]
    sources = ["# 来源与声明", "", "仅供本地核对，需另行确认再分发依据。", ""]
    deps = ["# 依赖与外部资源", ""]
    blockers = ["# 待核对事项", ""]
    for row in rows:
        key, src = row["id"], row["source"]
        sources.extend([f"## {key}", "", f"{src['author']} · {src['license']} · {src['sourceCommit']}",
                        "", src["attribution"], ""])
        deps.extend([f"## {key}", ""])
        for name, values in dict(src["dependencies"], external=src["externalResources"]).items():
            deps.append("- " + name + "　" + ("、".join(values) or "无"))
        deps.append("")
        if row["blockers"]:
            blockers.append("- " + key + "　" + "、".join(row["blockers"]))
    return refresh(kit.OUT / "compliance", {
        "SOURCES.md": "\n".join(sources).encode(), "DEPENDENCIES.md": "\n".join(deps).encode(),
        "BLOCKERS.md": ("\n".join(blockers) + "\n").encode(), "LICENSE_STATUS.json": kit.encode(rows)})
