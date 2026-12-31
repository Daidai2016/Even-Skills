"""Create local proposals. Only explicit, reviewed paths can enter a package."""
from pathlib import PurePosixPath
import re

import candidate as kit
from local_output import create, identifier, read_json, refresh

SCAFFOLDS = kit.HERE / "scaffolds"
TYPES = read_json(SCAFFOLDS / "types.json")
EXTRA = {"SAFETY.md", "EXPECTED_RESULTS.md", "RECOVERY.md"}
HOSTS = {"photoshop-single": "photoshop", "photoshop-batch": "photoshop", "illustrator": "illustrator"}


def defaults(kind, key, version="01"):
    if kind in HOSTS:
        base = "scripts/" + HOSTS[kind]
        return [f"{base}/jsx/{key.replace('-', '_')}_v{version}.jsx", f"{base}/docs/{key}.md",
                f"{base}/examples/{key}/README.md"]
    if kind == "general-script":
        return [f"scripts/common/{key}/main.py"]
    if kind == "plugin":
        return [f"plugins/{key}/README.md"]
    base = f"AI_Skills/{key}"
    names = [f"{base}/SKILL.md", f"{base}/agents/openai.yaml", f"docs/public/skills/{key}.md"]
    if kind == "video-tool":
        names.append(f"{base}/scripts/requirements.txt")
    return names


def location(key):
    return kit.local(kit.OUT / "drafts" / identifier(key))


def init(entries, kind, key):
    root = location(key)
    kit.require(kind in TYPES and key not in entries, "类型无效或 ID 已登记")
    kit.require(kind != "general-script" or key not in ("distribution", "docs"), "保留目录不能作为组件")
    names = defaults(kind, key)
    proposal = dict(id=key, kind=kind, status="draft", publish=False, registered=False,
                    schemaVersion=2, packageFormat=2, licenseStatus="pending", hold="待审核，禁止打包",
                    entry=names[0], sources=names, runtime=[], dependencies=[], permissions=[],
                    sideEffects=[], licenseFiles=[], revision=1, version="01" if kind in HOSTS else "0.1.0")
    files = {"component.json": kit.encode(proposal)}
    for name, body in read_json(SCAFFOLDS / "documents.json").items():
        if name in EXTRA and kind in ("standard-skill", "professional-skill"):
            continue
        files[name] = f"# {key} · {body}\n\n{TYPES[kind]}。草稿，禁止转发。\n".encode()
    return create(root, files)


def allowed(kind, key, name):
    kit.safe_name(name)
    kit.text_ok(name.encode())
    ext = PurePosixPath(name).suffix.lower()
    if ext not in (".md", ".txt", ".yaml", ".json", ".py", ".jsx", ".ps1"):
        return False
    if kind in HOSTS:
        base = "scripts/" + HOSTS[kind]
        return (name in defaults(kind, key)[1:] or
                re.fullmatch(f"{base}/jsx/{key.replace('-', '_')}_v[0-9]{{2,}}[.]jsx", name))
    if kind == "plugin":
        return name.startswith(f"plugins/{key}/")
    if kind == "general-script":
        return name.startswith(f"scripts/common/{key}/") and key not in ("distribution", "docs")
    return name.startswith(f"AI_Skills/{key}/") or name == f"docs/public/skills/{key}.md"


def scan(text, name, paths):
    issues = set()
    if re.search(r"https?://|#include|evalFile\s*\(|\b(?:import|require)\b", text):
        issues.add("external-reference")
    if re.search(r"(?i)\b(?:saveAs|save|remove|unlink|write\w*|rename|mkdir|rmtree)\s*\(", text):
        issues.add("write-risk")
    if re.search(r"(?i)\b(?:requests|socket|urlopen|curl|fetch)\b", text):
        issues.add("network-risk")
    for _, link in kit.LINK.findall(text):
        target = link.partition("#")[0]
        if not target:
            continue
        if ":" in target or target.startswith("/") or "\\" in target or ".." in target.split("/"):
            issues.add("external-or-parent-link")
        elif str(PurePosixPath(name).parent / target) not in paths:
            issues.add("missing-link")
    return sorted(issues)


def inspect(entries, key):
    root = location(key)
    draft = read_json(root / "component.json")
    kind, paths = draft["kind"], draft["sources"]
    kit.require(key not in entries and draft["id"] == key and kind in TYPES
                and draft["status"] == "draft" and draft["publish"] is False
                and draft["registered"] is False and draft["licenseStatus"] == "pending" and draft["hold"],
                "仅可检查未登记草稿")
    kit.require(isinstance(paths, list) and 1 <= len(paths) <= 64 and draft["entry"] in paths
                and all(allowed(kind, key, n) for n in paths)
                and len(paths) == len({n.lower() for n in paths}), "来源越界或重复")
    if kind in HOSTS:
        kit.require(re.fullmatch(r"[0-9]{2,}", draft["version"]), "脚本版本无效")
    required = defaults(kind, key, draft["version"])
    if kind == "general-script":
        kit.require(draft["entry"].endswith((".py", ".ps1", ".jsx")), "通用脚本入口无效")
        required = [draft["entry"]]
    else:
        kit.require(draft["entry"] == required[0], "草稿入口与类型或版本不符")
    kit.require((kit.ROOT / ".git").exists(), "登记检查需要本仓 Git 提交")
    head = kit.git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    kit.require(re.fullmatch("[a-f0-9]{40}", head), "本地提交无效")
    rows = []
    total = 0
    for name in paths:
        row = dict(path=name, issues=[])
        rows.append(row)
        raw = kit.git("ls-tree", "-lz", head, "--", name)
        if not raw:
            row["issues"].append("missing")
            continue
        meta, actual = raw.rstrip(b"\0").split(b"\t", 1)
        mode, typ, oid, size = meta.split()
        kit.require(actual.decode() == name and mode in (b"100644", b"100755") and typ == b"blob",
                    "拒绝目录、链接和子模块")
        total += int(size)
        kit.require(total <= kit.LIMIT, "超出检查范围")
        data = kit.git("cat-file", "blob", oid.decode())
        try:
            text = kit.text_ok(data)
        except ValueError:
            row["issues"].append("private-or-invalid-text")
            continue
        row.update(sha256=kit.sha(data), issues=scan(text, name, paths))
        if name.endswith("requirements.txt"):
            row["requirementCount"] = sum(bool(s.strip()) and not s.lstrip().startswith("#")
                                          for s in text.splitlines())
    pending = ["license-review", "profile-review", "source-review"]
    for field in ("runtime", "dependencies", "permissions", "sideEffects", "licenseFiles"):
        if not draft.get(field):
            pending.append(field)
    missing = sorted(set(required) - set(paths))
    if missing:
        pending.append("required-files")
    if kind == "plugin":
        pending.append("manifest-allowlist")
    data = dict(id=key, kind=kind, sourceCommit=head, files=rows, pending=pending, missing=missing,
                status="draft", registered=False, publish=False)
    lines = [f"# {key} · {kind} 登记预检", "", "仅检查明确列出的已提交文件，禁止转发。",
             "", head, "", "待核对 " + "、".join(pending), ""]
    lines.extend("- 未列出 " + n for n in missing)
    for row in rows:
        lines.append("- " + row["path"] + " " + row.get("sha256", "—") + " " + ", ".join(row["issues"]))
    return refresh(root / "inspection", {"registration-preview.json": kit.encode(data),
                                          "INSPECTION.md": ("\n".join(lines) + "\n").encode()})
