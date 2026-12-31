"""Separate component development, packaging and adoption."""
import candidate as kit
from local_output import create, identifier
import registration
import standards
import versions

STATES = ("experimental", "developing", "candidate", "validated", "stable", "deprecated", "retired")
SANDBOX = kit.ROOT / "work" / "component-tests"
SCOPES = ("experimental", "independent", "managed-source", "collection")


def entry(entries, key):
    row = standards.registry("registry/lifecycle")[identifier(key)]
    item = entries[key]
    kind = {"photoshop": "photoshop-batch" if item.get("hold") else "photoshop-single"}.get(
        item["profile"], item["profile"])
    kit.require(set(row) == {"state", "scope", "kind", "related"} and row["state"] in STATES
                and row["scope"] in SCOPES and row["kind"] == kind
                and (row["scope"] == "collection") == ("members" in item)
                and isinstance(row["related"], list) and len(set(row["related"])) == len(row["related"])
                and all(k in entries and k != key for k in row["related"]), "生命周期登记无效 " + key)
    pointers = versions.inventory(key)
    kit.require(row["state"] != "stable" or pointers["stable"] and not item.get("hold"),
                "稳定状态必须有明确稳定版")
    kit.require(not item.get("hold") or row["state"] not in ("validated", "candidate"),
                "暂缓组件不能标记为候选或已验证")
    return dict(row, id=key, distribution=item.get("status", "preview"),
                candidate=pointers["candidate"], stable=pointers["stable"], rollback=pointers["rollback"],
                publish=False)


def impact(entries, key):
    records = standards.registry("registry/lifecycle")
    paths = set(entries[key].get("inputs", {}))
    shared = {k for k, i in entries.items() if k != key and paths.intersection(i.get("inputs", {}))}
    shared.update(records[key]["related"])
    shared.update(k for k in records if key in records[k]["related"])
    bundles = sorted(k for k, item in entries.items() if {key, *shared}.intersection(item.get("members", [])))
    return dict(id=key, scope=records[key]["scope"], sharedSources=sorted(shared), collections=bundles,
                members=entries[key].get("members", []), publish=False)


def sandbox(entries, key, kind=None):
    identifier(key)
    base = None
    if key in entries:
        existing = entry(entries, key)
        kit.require(not entries[key].get("hold") and kind in (None, existing["kind"]),
                    "暂缓组件或类型不匹配，不能建立开发副本")
        kind = existing["kind"]
        base = dict(sourceCommit=entries[key]["sourceCommit"], recipeSHA256=kit.sha(kit.encode(entries[key])),
                    version=versions.label(entries[key]), scope=existing["scope"])
    kit.require(kind in registration.TYPES, "须指定本仓可开发的单项类型")
    info = dict(schemaVersion=1, repository=kit.REPOSITORY, id=key, kind=kind, base=base,
                state="experimental", scope="experimental", publish=False)
    folder = create(kit.local(SANDBOX / key), {
        "ISOLATION.json": kit.encode(info),
        "CHANGELOG.md": "# 实验记录\n\n目标与边界\n\n修改项\n\n验证与回退\n".encode(),
        "README.md": "candidate/ 存放实验副本，cases/ 仅放脱敏用例。禁止使用原件或覆盖现有入口。\n".encode()})
    for sub in ("candidate", "cases"):
        kit.local(folder / sub).mkdir()
    return folder
