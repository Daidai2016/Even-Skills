"""Immutable recipes, with explicit per-member pins for historical collections."""
from contextlib import contextmanager
import re

import candidate as kit
from local_output import create, identifier, read_json
import standards

REF = r"v(?:[0-9]{2,}|[0-9]+\.[0-9]+\.[0-9]+)-r[1-9][0-9]*"


def label(item):
    return f"v{item['version']}-r{item['revision']}"


def inventory(key):
    row = standards.registry("registry/versions")[identifier(key)]
    history = row["history"]
    kit.require(isinstance(history, dict) and set(row) == {"candidate", "stable", "rollback", "history"}
                and all(re.fullmatch(REF, ref) for ref in history)
                and all(row[k] is None or row[k] in history for k in ("candidate", "stable", "rollback"))
                and (row["rollback"] is None or row["stable"] and row["stable"] != row["rollback"]),
                "版本指针或历史编号无效 " + key)
    return row


def recipe(key, ref):
    kit.require(re.fullmatch(REF, ref), "历史版本号无效")
    history = inventory(key)["history"]
    kit.require(ref in history, "未登记的历史版本 " + key)
    pin = history[ref]
    item = read_json(kit.HERE / "recipes" / key / (ref + ".json"), kit.LIMIT)
    kit.require(item["id"] == key and label(item) == ref and not item.get("hold")
                and kit.sha(kit.encode(item)) == pin["recipeSHA256"]
                and item["sourceCommit"] == pin["sourceCommit"]
                and re.fullmatch("[0-9a-f]{40}", pin["templateCommit"])
                and isinstance(pin["members"], dict) and set(item.get("members", [])) == pin["members"].keys()
                and len(pin["artifacts"]) == 3
                and all(re.fullmatch("[0-9a-f]{64}", x) for x in pin["artifacts"].values()),
                "历史配方或锁定信息不符 " + key)
    return item, pin


def frozen(key, ref):
    item, pin = recipe(key, ref)
    packages, bundles = [item], []
    if "members" in item:
        packages, bundles = [], [item]
        for member in item["members"]:
            part, lock = recipe(member, pin["members"][member])
            kit.require("members" not in part, "禁止嵌套合集")
            packages.append(part)
    return kit.parse(dict(schemaVersion=2, repository=kit.REPOSITORY, sourceCommit=item["sourceCommit"],
                          packages=packages, bundles=bundles))


def verify(candidate, pin):
    kit.inspect_archive(candidate[1], candidate[0], candidate[2])
    actual = {p.name: kit.sha(data) for p, data in kit.artifacts(candidate).items()}
    kit.require(actual == pin["artifacts"], "历史 ZIP、报告或校验文件不一致")
    return actual


@contextmanager
def templates(key, ref):
    pin = inventory(key)["history"][ref]
    token = kit.TEMPLATE_COMMIT.set(pin["templateCommit"])
    try:
        yield pin
    finally:
        kit.TEMPLATE_COMMIT.reset(token)


def rebuild(key, ref, save=False):
    commit, entries = frozen(key, ref)
    with templates(key, ref) as pin:
        candidate = kit.archive(commit, entries, key)
    verify(candidate, pin)
    if save:
        create(standards.output("rebuilds", key, ref),
               {p.name: data for p, data in kit.artifacts(candidate).items()}, repeat=True)
    return candidate


def current(entries, key):
    item = entries[key]
    row = inventory(key)
    if item.get("hold"):
        kit.require(row["candidate"] is None, "暂缓组件不得指定候选")
    else:
        ref = label(item)
        kit.require(row["candidate"] == ref, "候选版本未登记 " + key)
        _, group = frozen(key, ref)
        kit.require(all(kit.encode(entries[k]) == kit.encode(part) for k, part in group.items()),
                    "同版本配方或成员变化，请新增修订 " + key)
    return row


def check(entries, key):
    row = current(entries, key)
    folder = kit.local(kit.HERE / "recipes" / key)
    names = {path.name for path in folder.iterdir()} if folder.exists() else set()
    kit.require(names == {ref + ".json" for ref in row["history"]}, "历史文件与版本索引不符 " + key)
    for ref in row["history"]:
        rebuild(key, ref)
    return dict(id=key, verified=list(row["history"]), candidate=row["candidate"], publish=False)


def draft(commit, entries, key):
    item = entries[key]
    kit.require(not item.get("hold"), "暂缓组件不能生成版本提案")
    ref = label(item)
    kit.require((kit.ROOT / ".git").exists(), "版本提案须在本仓完整 Git 克隆内生成")
    kit.require(ref not in inventory(key)["history"], "版本已占用，请新增修订")
    members = {m: current(entries, m)["candidate"] for m in item.get("members", [])}
    candidate = kit.archive(commit, entries, key)
    pin = dict(sourceCommit=item["sourceCommit"], recipeSHA256=kit.sha(kit.encode(item)),
               templateCommit=kit.git("rev-parse", "HEAD").decode().strip(), members=members,
               artifacts={p.name: kit.sha(data) for p, data in kit.artifacts(candidate).items()})
    for name in (key, *members):
        for path, digest in entries[name].get("templates", {}).items():
            kit.committed_template(path, digest, pin["templateCommit"])
    verify(candidate, pin)
    return create(standards.output("version-drafts", key, ref),
                  {ref + ".json": kit.encode(item), "PIN.json": kit.encode({ref: pin})})
