"""Read-only inventory. Never promote an old ZIP based on its name or mtime."""
import re
import struct
import zipfile

import candidate as kit
import readiness
import verify_delivery


def current(row):
    if row.get("withdrawn"):
        return "withdrawn"
    if row["state"] != "current":
        return {"partial": "missing", "damaged": "invalid-checksum"}.get(row["state"], row["state"])
    if "failed" in row["validation"].values():
        return "failed"
    return "current"


def previous(path, item, version, revision):
    checksum = kit.local(kit.OUT / "checksums" / (path.stem + ".sha256"))
    if not checksum.exists():
        return "missing"
    meta = verify_delivery.verify(kit.local(path), checksum=checksum)
    if readiness.withdrawn(path.stem, verify_delivery.sha(verify_delivery.read(path, verify_delivery.MAX_BYTES))):
        return "withdrawn"
    if not item or not item.get("version") or meta["id"] != item["id"]:
        return "unregistered"
    if version == item["version"] and int(revision) < item["revision"]:
        return "superseded"
    if tuple(map(int, version.split("."))) < tuple(map(int, item["version"].split("."))):
        return "earlier-version"
    return "unregistered"


def collect(commit, entries, key=None):
    kit.require(not key or key in entries, "未知组件")
    rows = readiness.collect(commit, entries, key)
    result = [dict(id=r["id"], file=r["file"], state=current(r), publish=False) for r in rows]
    known = {r["file"] for r in rows}
    pattern = re.escape(kit.REPOSITORY) + r"-(" + kit.ID + r")-v([0-9.]+)-r([0-9]+)-(?:preview|release-candidate)\.zip"
    for path in sorted(kit.local(kit.OUT / "packages").glob("*.zip")):
        if path.name in known:
            continue
        match = re.fullmatch(pattern, path.name)
        if not match or match[1] not in entries:
            if not key:
                result.append(dict(id=None, file=None, state="unregistered", publish=False))
            continue
        name, version, revision = match.groups()
        if key and key != name:
            continue
        try:
            state = previous(path, entries[name], version, revision)
        except readiness.ERRORS + (zipfile.BadZipFile, struct.error, RuntimeError, IndexError, EOFError):
            state = "invalid-checksum"
        result.append(dict(id=name, file=path.name, state=state, publish=False))
    return result
