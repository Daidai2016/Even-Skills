"""Content-bound local review snapshots. No copies of assets or evidence."""
import json
import re

import candidate as kit
from local_output import create, read_json
import standards
import test_session

NAME = r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{8}-[0-9a-f]{64}"
FILES = {"FILES.json", "VALIDATION.json", "PROVENANCE.json", "CHANGELOG.md", "BLOCKERS.md"}


def paths(key):
    folder = standards.output("snapshots", key)
    if not folder.exists():
        return []
    result = sorted(folder.iterdir(), reverse=True)
    kit.require(all(re.fullmatch(NAME, f.name) and kit.local(f).is_dir() for f in result), "快照目录异常")
    return result


def encode(data, stamp, tool=None):
    issues = data["blockers"]
    payload = {"FILES.json": kit.encode(data["files"]),
               "VALIDATION.json": kit.encode(data["validation"]),
               "PROVENANCE.json": kit.encode(data["provenance"]),
               "CHANGELOG.md": ("# 本地版本记录\n\n" + data["change"] + "\n").encode(),
               "BLOCKERS.md": ("# 快照时待核项\n\n" + ("\n".join("- " + i for i in issues) or "无") + "\n").encode()}
    header = dict(schemaVersion=1, snapshot=stamp, publish=False, tool=tool or kit.VERSION, identity=data["identity"],
                  blockers=issues, hashes={n: kit.sha(b) for n, b in payload.items()})
    payload["SNAPSHOT.json"] = kit.encode(header)
    return payload


def save(data):
    kit.require(data["snapshotAllowed"], "候选、来源、试用或验收存在异常，不能生成快照")
    stamp = test_session.new_id()
    payload = encode(data, stamp)
    name = stamp + "-" + kit.sha(payload["SNAPSHOT.json"])
    return create(standards.output("snapshots", data["identity"]["componentId"], name), payload)


def load(key, name):
    kit.require(re.fullmatch(NAME, name), "快照名称无效")
    path = standards.output("snapshots", key, name)
    spec = standards.config("contracts/snapshot-v1")
    kit.require(set(spec["files"]) == FILES and {p.name for p in path.iterdir()} == FILES | {"SNAPSHOT.json"},
                "快照文件不完整")
    head = read_json(path / "SNAPSHOT.json")
    stamp, digest = name.rsplit("-", 1)
    kit.require(kit.sha((path / "SNAPSHOT.json").read_bytes()) == digest and head["snapshot"] == stamp
                and head["publish"] is False and head["schemaVersion"] == 1 and head["hashes"].keys() == FILES
                and head["identity"]["componentId"] == key and head["identity"]["repository"] == kit.REPOSITORY,
                "快照身份或摘要错误")
    values = {}
    for n, h in head["hashes"].items():
        f = kit.local(path / n)
        kit.require(f.is_file() and f.stat().st_size <= kit.LIMIT, "快照附件无效")
        raw = f.read_bytes()
        kit.require(kit.sha(raw) == h, "快照内容已改变")
        if n.endswith(".json"):
            values[n] = json.loads(kit.text_ok(raw), object_pairs_hook=kit.unique)
    return head, values


def inventory(key):
    rows = []
    for path in paths(key):
        try:
            head, _ = load(key, path.name)
            rows.append(dict(id=key, name=path.name, identity=head["identity"], integrity="valid"))
        except standards.ERRORS:
            rows.append(dict(id=key, name=path.name, integrity="invalid"))
    return rows


def check(data, name=None):
    key = data["identity"]["componentId"]
    if not name:
        found = paths(key)
        if not found:
            return dict(state="missing")
        name = found[0].name
    head, _ = load(key, name)
    kit.require(head["tool"] in ("1.5.0", "1.6.0", "1.6.1", "1.7.0", "1.8.0", "1.9.0", kit.VERSION), "不支持的快照工具版本")
    live = encode(data, head["snapshot"], head["tool"])
    current = kit.sha(live["SNAPSHOT.json"]) == name.rsplit("-", 1)[1]
    return dict(name=name, state="current" if current else "stale")
