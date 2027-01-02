"""Materialize only the approved archive, checksum and redacted public metadata."""
import candidate as kit
from local_output import create
import release_approval
import standards
import verify_delivery as verifier
import versions


def prepare(commit, entries, key, *, save=False, verify=False):
    decision = release_approval.check(commit, entries, key)
    kit.require(decision["state"] == "approved", "尚无有效的人工批准")
    bound = decision["basis"]
    identity = bound["identity"]
    ref = versions.label(entries[key])
    name = f"{kit.REPOSITORY}-{key}-{ref}-release-candidate"
    filename = name + ".zip"
    digest = identity["zipSHA256"]
    archive = verifier.read(kit.local(kit.OUT / "packages" / filename), verifier.MAX_BYTES)
    kit.require(kit.sha(archive) == digest, "验收原包已变化")
    meta = verifier.inspect(archive, name)
    sums = verifier.read(kit.local(kit.OUT / "checksums" / (name + ".sha256")), 512)
    kit.require(sums == f"{digest}  {filename}\n".encode(), "原校验文件已变化")
    manifest = verifier.manifest(meta, filename, digest, decision["expiresOn"])
    raw = kit.encode(manifest)
    files = {filename: archive, name + ".sha256": sums, "release-manifest.json": raw}
    if save or verify:
        target = standards.output("releases", key, ref)
        if save:
            create(target, files)
        kit.require({p.name for p in target.iterdir()} == set(files), "正式交付文件清单不符")
        for part, content in files.items():
            kit.require(verifier.read(kit.local(target / part), len(content)) == content, "正式交付字节不符")
    return dict(manifest=manifest, manifestSHA256=kit.sha(raw), publish=False)
