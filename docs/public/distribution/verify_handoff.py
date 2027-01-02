"""Run a trusted copy with python -IB. Never import or execute files from the handoff."""
import argparse
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import sys
import zipfile

# Embedded for standalone use. Tests pin this parser to the C5 ZIP verifier.
# Never import the verifier inside the directory under review.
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


def release_fields(obj, files=None):
    """Only the two single-component contracts have a format-3 interpretation."""
    repo = obj["sourceRepository"]
    target = {"Even-Skills": ("large-format-preflight", "standard-skill", "skill", "personal-projects"),
              "Even-Automation": ("artboard-audit", "illustrator", "jsx", "personal-noncommercial")}[repo]
    info = obj["release"]
    check(isinstance(info, dict) and set(info) == {
        "policy", "model", "termsVersion", "termsSHA256", "noticeSHA256", "validUntil",
        "contractSHA256", "author", "attribution"})
    check((obj["id"], obj["profile"], obj["type"], info["model"]) == target
          and obj["buildRules"] == obj["builderVersion"] == "1.9.0" and obj["packageFormat"] == 3
          and obj["status"] == "release-candidate" and obj["licenseStatus"] == "restricted"
          and obj["publish"] is False and "members" not in obj
          and obj["licenseFiles"] == ["LICENSE.txt", "NOTICE.txt"])
    check(info["policy"] == "original-restricted"
          and info["contractSHA256"] == "59211c3a678be1b35611e1fe0eee98b12072244626e056992a32512e5b4bc8de"
          and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", info["termsVersion"])
          and re.fullmatch(SHA, info["termsSHA256"]) and re.fullmatch(SHA, info["noticeSHA256"])
          and info["termsSHA256"] != info["noticeSHA256"])
    until = info["validUntil"]
    check(until == "perpetual" or date.fromisoformat(until).isoformat() == until)
    for field in ("author", "attribution"):
        value = info[field]
        check(isinstance(value, str) and value == value.strip() and 0 < len(value) <= 160
              and value.isprintable() and value.casefold() not in ("pending", "unknown", "tbd", "n/a")
              and not re.search("待核|待确认|未确认|待填写", value))
    if files is not None:
        check({"LICENSE.txt", "NOTICE.txt", "README.md", "THIRD_PARTY.md"} <= files.keys(), "缺少授权声明")
        terms, notice = files["LICENSE.txt"], files["NOTICE.txt"]
        check(sha(terms) == info["termsSHA256"] and sha(notice) == info["noticeSHA256"])
        text = terms.decode("utf-8-sig")
        credit = notice.decode("utf-8-sig")

        def contains(document, field):
            # A longer version, model or account name cannot stand in for the agreed value.
            token = re.escape(info[field])
            return re.search(r"(?<![A-Za-z0-9_.+-])" + token + r"(?![A-Za-z0-9_+-]|\.[A-Za-z0-9])", document)

        check(all(contains(text, k) for k in ("termsVersion", "model", "validUntil"))
              and all(contains(credit, k) for k in ("author", "attribution"))
              and not re.search(r"待核|待确认|待填写|\bTBD\b", text + credit, re.I))
        check(files["THIRD_PARTY.md"].strip() and b"LICENSE.txt" in files["README.md"]
              and b"NOTICE.txt" in files["README.md"])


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
    check(re.fullmatch("[a-f0-9]{40}", obj["sourceCommit"]) and re.fullmatch(SHA, obj["recipeSHA256"]))
    fmt = obj.get("packageFormat", 1)
    check(type(fmt) is int and fmt in (1, 2, 3))
    if fmt == 3:
        check(member is None)
        release_fields(obj, files)
        fixed = {"LICENSE.txt", "NOTICE.txt", "PACKAGE.json", "THIRD_PARTY.md", "CHANGELOG.md", "README.md"}
        content = set(files) - fixed
        inputs = obj["inputs"]
        check(isinstance(inputs, dict) and all(re.fullmatch(SHA, digest) for digest in inputs.values()))
        if kind == "skill":
            check(set(inputs) == {"AI_Skills/" + n for n in content} | {"docs/public/skills/" + key + ".md"},
                  "技能内容与声明输入不一致")
            check(all(n in (key + "/SKILL.md", key + "/agents/openai.yaml")
                      or re.fullmatch(key + r"/references/[a-z0-9_-]+\.md", n) for n in content))
            check(all(sha(files[n]) == obj["inputs"]["AI_Skills/" + n] for n in content))
        else:
            expected = "artboard_audit_v" + version + ".jsx"
            script = "scripts/illustrator/jsx/" + expected
            check(set(inputs) == {script, "scripts/illustrator/docs/" + key + ".md",
                                  "scripts/illustrator/examples/" + key + "/README.md"})
            check(content == {expected, "EXAMPLE.md"} and obj["entry"] == expected
                  and files["EXAMPLE.md"].strip() and sha(files[expected]) == inputs[script])
    else:
        check(obj["status"] == "preview" and obj["publish"] is False and obj["licenseStatus"] == "pending"
              and "release" not in obj)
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
    suffix = "release-candidate" if obj.get("packageFormat") == 3 else "preview"
    check(stem == "{sourceRepository}-{id}-v{version}-r{revision}-".format(**obj) + suffix, "文件名不匹配")
    return obj


def regular(path, directory=False):
    info = path.lstat()
    check(not path.is_symlink() and not getattr(info, "st_file_attributes", 0) & 1024)
    check(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1)


def read(path, limit):
    regular(path)
    with path.open("rb") as f:
        data = f.read(limit + 1)
    check(0 < len(data) <= limit)
    return data


def check_zip(raw, stem, identity):
    check(len(raw) <= MAX_BYTES)
    meta = inspect(raw, stem)
    check(meta["id"] == identity["componentId"] and meta["version"] == identity["version"]
          and meta["revision"] == identity["revision"] and meta["sourceCommit"] == identity["sourceCommit"]
          and meta["sourceRepository"] == identity["repository"])
    # Format 1 hashes a projection, while the delivery identity hashes the entire recipe.
    if meta.get("packageFormat") in (2, 3):
        check(meta["recipeSHA256"] == identity["recipeSHA256"])
    return meta


def verify(folder, expected):
    folder = Path(folder).absolute()
    check(folder.resolve(strict=True) == folder and re.fullmatch(SHA, expected))
    regular(folder, True)
    raw = read(folder / "DELIVERY.json", 16384)
    check(sha(raw) == expected)
    doc = json.loads(raw.decode(), object_pairs_hook=unique)
    check(set(doc) == {"schemaVersion", "status", "publish", "identity", "files"}
            and type(doc["schemaVersion"]) is int and doc["publish"] is False
            and (doc["schemaVersion"], doc["status"]) in ((1, "preview"), (2, "release-candidate")))
    ident = doc["identity"]
    check(set(ident) == {"repository", "componentId", "sourceCommit", "version", "revision",
                           "recipeSHA256", "zipSHA256"})
    check(ident["repository"] in ("Even-Skills", "Even-Automation")
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", ident["componentId"])
            and re.fullmatch(r"[0-9]{2,}|[0-9]+\.[0-9]+\.[0-9]+", ident["version"])
            and type(ident["revision"]) is int and ident["revision"] > 0
            and re.fullmatch("[a-f0-9]{40}", ident["sourceCommit"])
            and re.fullmatch(SHA, ident["recipeSHA256"]) and re.fullmatch(SHA, ident["zipSHA256"]))
    stem = "{repository}-{componentId}-v{version}-r{revision}-".format(**ident) + doc["status"]
    check(len(stem) <= 190)
    zip_name, checksum = stem + ".zip", stem + ".sha256"
    names = {zip_name, checksum, "README.md", "verify_delivery.py"}
    check(set(doc["files"]) == names and {p.name for p in folder.iterdir()} == names | {"DELIVERY.json"})
    files = {}
    for name in names:
        data = read(folder / name, MAX_BYTES if name == zip_name else MAX_PAYLOAD)
        check(sha(data) == doc["files"][name])
        files[name] = data
    check(doc["files"][zip_name] == ident["zipSHA256"]
            and files[checksum] == f"{ident['zipSHA256']}  {zip_name}\n".encode())
    return check_zip(files[zip_name], stem, ident)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="离线只读核对五件交付文件，必须独立取得可信清单摘要")
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        result = verify(args.directory, args.sha256)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, EOFError, IndexError,
            RuntimeError, OverflowError, struct.error, zipfile.BadZipFile):
        sys.exit("校验失败，请核实交付文件和可信清单摘要")
    print(result["id"], "交付完整性通过。未执行包内代码，来源可信度、使用效果及授权仍需独立核实。")
