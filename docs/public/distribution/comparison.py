"""Compare local snapshots or versioned ZIPs. Never transfer approvals."""
import io
import re
import zipfile

import candidate as kit
import readiness
import snapshot
import verify_delivery


def view(data):
    files = data["FILES.json"]
    policy = data["VALIDATION.json"]["policy"]
    source = data["PROVENANCE.json"].copy()
    dependencies = source.pop("dependencies")
    for name in ("sourceCommit", "recipeSHA256"):
        source.pop(name, None)
    return dict(package=files["package"], entry=files["entry"], dependencies=dependencies,
                permissions=files["permissions"], effects=files["effects"], risk=policy["risk"],
                policy=policy["policySHA256"], license=source, delivery=files["delivery"].get("files", {}))


def resolve(key, ref):
    if re.fullmatch(snapshot.NAME, ref):
        head, data = snapshot.load(key, ref)
        return dict(view(data), source=head["identity"]["sourceCommit"], method="snapshot")
    kit.require(re.fullmatch(r"v[0-9]+(?:\.[0-9]+\.[0-9]+)?-r[1-9][0-9]*", ref), "请使用快照 ID 或 v版本-r修订")
    stem = f"{kit.REPOSITORY}-{key}-{ref}-preview"
    kit.safe_name(stem)
    formal = stem.removesuffix("preview") + "release-candidate"
    if kit.local(kit.OUT / "packages" / (formal + ".zip")).exists():
        kit.require(not kit.local(kit.OUT / "packages" / (stem + ".zip")).exists(), "同版存在两种包格式")
        stem = formal
    path = kit.local(kit.OUT / "packages" / (stem + ".zip"))
    sums = kit.local(kit.OUT / "checksums" / (stem + ".sha256"))
    raw = verify_delivery.read(path, verify_delivery.MAX_BYTES)
    digest = kit.sha(raw)
    kit.require(verify_delivery.read(sums, 512) == f"{digest}  {stem}.zip\n".encode(), "归档摘要错误")
    meta = verify_delivery.inspect(raw, stem)
    kit.require(key == meta["id"], "版本与组件 ID 不符")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        hashes = {n[len(stem)+1:]: kit.sha(archive.read(n)) for n in archive.namelist()}
    return dict(package=hashes, entry=meta["entry"], dependencies=meta.get("dependencies"),
                permissions=meta.get("permissions"), effects=meta.get("sideEffects"), risk=meta.get("riskLevel"),
                policy=None, license=meta.get("licenseFiles"), delivery=None, source=meta["sourceCommit"],
                withdrawn=readiness.withdrawn(stem, digest), method="local-zip")


def compare(key, before, after):
    a, b = resolve(key, before), resolve(key, after)
    old, new = a["package"], b["package"]
    kit.require(a["method"] == b["method"], "请比较两份快照或两个本地归档")
    changed = sorted(n for n in old.keys() & new.keys() if old[n] != new[n])
    added, removed = sorted(new.keys() - old.keys()), sorted(old.keys() - new.keys())
    fields = {k: dict(before=a[k], after=b[k]) for k in a if k != "package" and a[k] != b[k]}
    review = set()
    names = set(changed + added + removed)
    if fields or names:
        review.update(("structure", "delivery"))
    if names - {"README.md", "CHANGELOG.md", "THIRD_PARTY.md", "checksums.sha256", "PACKAGE.json"} or (
            {"entry", "source", "dependencies", "permissions", "effects", "risk", "policy"} & fields.keys()):
        review.update(("simulation", "host", "manualReview", "recovery"))
    if any(n.endswith(("THIRD_PARTY.md", "LICENSE.txt", "NOTICE.txt")) for n in names) or (
            {"source", "license", "dependencies"} & fields.keys()):
        review.add("licenseReview")
    return dict(id=key, before=before, after=after, method=a["method"], added=added, removed=removed,
                changed=changed, differences=fields, suggestedChecks=sorted(review), inherited=False,
                unavailable=[k for k in a if a[k] is None or b[k] is None],
                note="归档仅按本地摘要核对，外部验收与授权信息须比较快照。", publish=False)
