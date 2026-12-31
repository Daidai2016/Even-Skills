"""Standalone preview verifier. No imports from the repository or ZIP."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys
import zipfile

MAX_BYTES = 10 * 1024 * 1024
MAX_PAYLOAD = 8 * 1024 * 1024
MAX_ENTRIES = 512
MANIFESTS = {"codex-design-visuals/.codex-plugin/plugin.json",
             "codex-design-workflows/.codex-plugin/plugin.json"}
ID = r"[a-z0-9]+(?:-[a-z0-9]+)*"
SHA = r"[0-9a-f]{64}"


def check(ok, message="包内记录无效"):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, limit):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit, "文件无效或过大")
    with path.open("rb") as source:
        data = source.read(limit + 1)
    check(0 < len(data) <= limit, "文件为空或过大")
    return data


def unique(items):
    result = {}
    for key, value in items:
        check(key not in result, "JSON 重复键")
        result[key] = value
    return result


def safe(name):
    check(0 < len(name) <= 190)
    if name in MANIFESTS:
        return
    for part in name.split("/"):
        check(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", part) and not part.endswith(".")
              and not re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", part),
              "路径不安全")


def metadata(files, repo=None, member=None):
    obj = json.loads(files["PACKAGE.json"].decode(), object_pairs_hook=unique)
    key, kind, version, rev = (obj[k] for k in ("id", "type", "version", "revision"))
    source = obj["sourceRepository"]
    check(source in ("Even-Skills", "Even-Automation") and (repo is None or source == repo))
    check(re.fullmatch(ID, key) and (member is None or key == member))
    safe(key)
    check(kind in (("skill", "plugin", "bundle") if source == "Even-Skills" else ("jsx", "bundle")))
    check(re.fullmatch(r"[0-9]{2,}" if kind == "jsx" else r"[0-9]+\.[0-9]+\.[0-9]+", version)
          and type(rev) is int and rev > 0)
    check(obj["status"] == "preview" and obj["publish"] is False and obj["licenseStatus"] == "pending")
    check(re.fullmatch("[a-f0-9]{40}", obj["sourceCommit"]) and re.fullmatch(SHA, obj["recipeSHA256"]))
    fmt = obj.get("packageFormat", 1)
    check(type(fmt) is int and fmt in (1, 2))
    check(obj["builderVersion"] in (("1.0.0",) if fmt == 1 else ("1.1.0", "1.2.0", "1.3.0", "1.4.0")))
    entry = obj["entry"]
    check(entry in files and "README.md" in files, "入口或说明缺失")
    hidden = set(files).intersection(MANIFESTS)
    check(not hidden or (kind == "plugin" and hidden == {entry}))
    if kind == "bundle":
        members = obj["members"]
        check(member is None and entry == "README.md" and isinstance(members, list)
              and 2 <= len(members) == len(set(members)))
        check({n.split("/")[0] for n in files if "/" in n} == set(members))
        check({n for n in files if "/" not in n} == {"README.md", "PACKAGE.json"})
        commits = {}
        for name in members:
            prefix = name + "/"
            part = {n[len(prefix):]: b for n, b in files.items() if n.startswith(prefix)}
            commits[name] = metadata(part, source, name)["sourceCommit"]
        check(fmt == 1 or obj["memberCommits"] == commits)
    else:
        check("members" not in obj and {"CHANGELOG.md", "THIRD_PARTY.md"} <= files.keys())
        if kind == "skill":
            check(entry == key + "/SKILL.md" and key + "/agents/openai.yaml" in files)
        elif kind == "plugin":
            check(entry == key + "/.codex-plugin/plugin.json" and entry in MANIFESTS)
            plugin = json.loads(files[entry], object_pairs_hook=unique)
            check(plugin["name"] == key and plugin["version"] == version)
        else:
            check(re.fullmatch(r"[a-z0-9_]+_v" + version + r"\.jsx", entry))
    return obj


def inspect(payload, stem):
    safe(stem)
    # Bound central directory processing before ZipFile creates its member list.
    sig, disk, start, count, total, size, offset, comment = struct.unpack("<4s4H2IH", payload[-22:])
    check(sig == b"PK\x05\x06" and disk == start == comment == 0 and 0 < count == total <= MAX_ENTRIES
          and size <= MAX_ENTRIES * 512 and offset + size == len(payload) - 22, "ZIP 目录异常")
    files, seen = {}, set()
    length = 0
    canonical = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive, zipfile.ZipFile(canonical, "w") as rebuilt:
        check(len(archive.infolist()) == total)
        for info in archive.infolist():
            path = info.orig_filename
            check(path == info.filename and path.startswith(stem + "/"), "根目录不符")
            name = path[len(stem) + 1:]
            safe(name)
            lower = name.lower()
            check(lower not in seen, "文件名冲突")
            seen.add(lower)
            check(info.compress_type == zipfile.ZIP_STORED and info.flag_bits == 0
                  and info.external_attr == 0o100644 << 16 and info.file_size == info.compress_size
                  and info.file_size > 0 and not info.extra and not info.comment, "ZIP 成员异常")
            length += info.file_size
            check(length <= MAX_PAYLOAD + 160000, "展开内容过大")
            files[name] = archive.read(info)
            fixed = zipfile.ZipInfo(path)
            fixed.create_system = 3
            fixed.external_attr = 0o100644 << 16
            rebuilt.writestr(fixed, files[name])
    check(canonical.getvalue() == payload and list(files) == sorted(files), "ZIP 格式或字节布局异常")
    for name in seen:
        parts = name.split("/")
        check(all("/".join(parts[:i]) not in seen for i in range(1, len(parts))), "路径类型冲突")
    sums = files.pop("checksums.sha256")
    check(sum(map(len, files.values())) <= MAX_PAYLOAD)
    check(sums == "".join(f"{sha(b)}  {n}\n" for n, b in sorted(files.items())).encode(), "内部校验失败")
    obj = metadata(files)
    check(stem == "{sourceRepository}-{id}-v{version}-r{revision}-preview".format(**obj), "文件名不匹配")
    return obj


def verify(path, digest=None, checksum=None):
    check(path.suffix == ".zip" and (digest is None) != (checksum is None), "需提供一项校验依据")
    if checksum is not None:
        line = read(checksum, 512).decode("ascii")
        match = re.fullmatch("(" + SHA + ")  " + re.escape(path.name) + r"\r?\n?", line)
        check(match, "校验文件格式或文件名不符")
        digest = match[1]
    payload = read(path, MAX_BYTES)
    check(re.fullmatch(SHA, digest) and sha(payload) == digest, "外部摘要不匹配")
    return inspect(payload, path.stem)


def main():
    parser = argparse.ArgumentParser(description="只读核对预览包，不解压、不执行")
    parser.add_argument("zip", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sha256")
    group.add_argument("--checksum", type=Path)
    args = parser.parse_args()
    try:
        obj = verify(args.zip, args.sha256, args.checksum)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, EOFError,
            struct.error, zipfile.BadZipFile, OverflowError, IndexError):
        sys.exit("校验失败，请核对文件、可信摘要及预览包格式")
    print(obj["id"], "完整性通过。请独立确认校验器及摘要来源，授权与实际效果仍待核对。")


if __name__ == "__main__":
    main()
