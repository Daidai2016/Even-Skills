"""Offline, candidate-only packaging. No imports from a parent or sibling repo."""
from contextvars import ContextVar
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tempfile
import zipfile

import profiles

VERSION = "1.9.1"
TEMPLATE_COMMIT = ContextVar("template_commit", default=None)
# New rules cannot silently reclassify an existing candidate.
LEGACY_IDS = frozenset({
    "chinese-lettering", "image-prompt-reverse", "even-blender", "promote-creative-workflow",
    "photo-story", "video-depth-pose", "xianxia-visual-director", "codex-design-visuals",
    "codex-design-workflows", "artboard-rename", "western-text-format", "large-format-single",
    "large-format-batch", "skill-pilots", "illustrator",
})
# The CLI version must never change an existing archive or its recipe digest.
FORMAT2_DEFAULT = "1.1.0"
RISK_FIELDS = ("sideEffects", "sharedDependencies", "conflicts")
RUNTIME_FIELDS = ("runtimeRequirements", "externalResources", "environmentChecks",
                  "networkPolicy", "outputPolicy", "validationPolicy", "distributionMode")
REVIEW_FIELDS = {*RUNTIME_FIELDS, "buildRules", "riskLevel", "sourceVersion", *RISK_FIELDS}
# Legacy archives use their original metadata and recipe projection, byte for byte.
FORMAT1_BUILDER = "1.0.0"
DECLARATIONS = ("runtime", "requiredDependencies", "optionalDependencies",
                "permissions", "licenseFiles", "verification")
V2_FIELDS = {*REVIEW_FIELDS, "profile", "sourceCommit", "packageFormat", *DECLARATIONS}
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SKILLS = HERE.parent.name == "public"
REPOSITORY = "Even-Skills" if SKILLS else "Even-Automation"
OUT = ROOT / "work" / "distribution"
LIMIT = 8 * 1024 * 1024
ID = r"[a-z0-9]+(?:-[a-z0-9]+)*"
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\n]+)\)")
PRIVATE = re.compile(
    r"(?i)(?:\b[A-Z]:[\\/]|/(?:users|home)/|codex_design_local|\.env\b|"
    r"-----BEGIN .*?PRIVATE KEY|(?:api[_-]?key|password|access_token)\s*[:=]\s*\S|"
    r"(?:ghp_|github_pat_|sk-)[a-z0-9_-]{18,}|://[^/\s]+:[^/\s]+@)"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def safe_name(name):
    require(isinstance(name, str) and len(name) <= 190, "无效路径")
    for part in name.split("/"):
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", part)
                and not part.endswith(".") and not PurePosixPath(part).is_absolute()
                and not re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", part),
                "路径含特殊字符、保留名或越界")


def extended(path):
    """Use Windows verbatim paths for deep, already validated local output directories."""
    name = str(path)
    if os.name != "nt" or name.startswith("\\\\?\\"):
        return path
    if name.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + name[2:])
    return Path("\\\\?\\" + name)


def local(path):
    require((path.is_relative_to(ROOT) or path.is_relative_to(extended(ROOT)))
            and ".." not in path.parts and path.resolve() == path and not path.is_symlink(), "路径越界或存在链接")
    return path


def text_ok(data):
    require(0 < len(data) <= LIMIT and b"\0" not in data, "文件为空、过大或非文本")
    text = data.decode("utf-8-sig")
    require(not PRIVATE.search(text), "发现本机路径或疑似凭据")
    return text


def unique(items):
    obj = {}
    for key, value in items:
        require(key not in obj, "JSON 重复键")
        obj[key] = value
    return obj


def validate_version(item):
    version = item["version"]
    pattern = r"\d{2,}" if item.get("type") == "jsx" else r"\d+\.\d+\.\d+"
    require(isinstance(version, str) and re.fullmatch(pattern, version), "版本不正确")
    require(type(item["revision"]) is int and item["revision"] > 0, "修订号须为正整数")


def package_path(name, source=False):
    # Hidden manifests are exact, profile-owned exceptions, never general path segments.
    if not profiles.is_manifest(name, source):
        safe_name(name)


def validate_item(item):
    key = item["id"]
    kind = item["type"]
    require(kind in (("skill", "plugin") if SKILLS else ("jsx",)), "组件类型不匹配")
    require(item["licenseStatus"] == ("restricted" if item.get("packageFormat") == 3 else "pending") and item["name"] and
            isinstance(item["dependencies"], list) and item["dependencies"], "缺少依赖或授权信息")
    for field in ("entry", "documentation"):
        package_path(item[field], source=True)
    if item["status"] == "blocked":
        require(item["hold"] and "inputs" not in item, "暂缓项需写明原因且不能配置打包文件")
        return
    require(item["status"] in ("preview", "release-candidate") and not item["hold"] and item["notice"] and item["changes"], "仅接受本地候选")
    validate_version(item)
    files = item["inputs"]
    require(isinstance(files, dict) and len(files) == len(set(f.lower() for f in files)), "重复路径")
    for name, digest in files.items():
        package_path(name, source=True)
        require(re.fullmatch("[a-f0-9]{64}", digest), "缺少文件摘要")
    profiles.validate(item, require)


def validate_declaration(item, bundle):
    require(re.fullmatch("[0-9a-f]{40}", item["sourceCommit"]), "需要组件来源提交")
    require(type(item["packageFormat"]) is int and item["packageFormat"] in (1, 2, 3),
            "包格式不支持")
    formal = item["packageFormat"] == 3
    if formal:
        import release_policy
        require(not bundle, "正式格式不接受合集")
        release_policy.recipe(item)
    else:
        require(not {"release", "releaseDocuments"}.intersection(item) and item.get("status") != "release-candidate", "预览配方不能声明发布")
    if bundle:
        require(not REVIEW_FIELDS.intersection(item), "风险说明应在各组件内登记")
        require(item["profile"] == "collection", "合集规则无效")
        return
    require(re.fullmatch(ID, item["profile"]), "规则名称无效")
    for field in DECLARATIONS[:-1]:
        values = item[field]
        require(isinstance(values, list) and all(isinstance(x, str) and x.strip() for x in values),
                "依赖或权限字段不完整")
    require(item["runtime"] and item["permissions"] and item["requiredDependencies"] == item["dependencies"],
            "缺少运行条件或依赖不一致")
    checks = {"host": "pending", "review": "pending"}
    if REVIEW_FIELDS.intersection(item):
        if item.get("buildRules") in ("1.4.0", "1.9.0"):
            require(item["id"] not in LEGACY_IDS and item["profile"] == (
                "standard-skill" if SKILLS else "illustrator")
                and not set(RUNTIME_FIELDS).intersection(item), "新规则仅供新增普通组件")
        elif item.get("buildRules") == "1.3.0":
            require(SKILLS and item["id"] == "video-depth-pose" and item["profile"] == "video-tool",
                    "此规则只开放独立视频工具")
            for key in RUNTIME_FIELDS[:3]:
                require(isinstance(item[key], list) and item[key]
                        and all(isinstance(x, str) and x.strip() for x in item[key]), "外部依赖缺失")
            require(item["networkPolicy"] == "offline" and item["outputPolicy"] == "new-only"
                    and item["validationPolicy"] == "local-models" and item["distributionMode"] == "preview",
                    "运行策略不符")
        else:
            require(not set(RUNTIME_FIELDS).intersection(item), "旧配方不能混入新规则")
        require((formal or (item["packageFormat"] == 2 and item["buildRules"] in ("1.2.0", "1.3.0", "1.4.0")))
                and item["sourceVersion"] == item["version"], "构建规则或源版本不匹配")
        require(item["riskLevel"] in ("medium", "high", "critical"), "风险等级无效")
        for field in RISK_FIELDS:
            require(isinstance(item[field], list)
                    and all(isinstance(x, str) and x.strip() for x in item[field]), "风险字段无效")
        require(item["sideEffects"] and item["conflicts"], "缺少操作影响或冲突说明")
        checks.update(structure="pending", simulation="pending")
    require(item["verification"] == checks, "验收状态需单独确认")
    for name in item["licenseFiles"]:
        safe_name(name)


def template(name, digest):
    safe_name(name)
    base = HERE if name.startswith("adapters/video_depth_pose/") else HERE / "templates"
    path = local(base / name)
    pin = TEMPLATE_COMMIT.get()
    if path.is_file():
        data = render(name, path.read_bytes())
        if sha(data) == digest:
            text_ok(data)
            return data
    return committed_template(name, digest, pin)


def committed_template(name, digest, pin):
    safe_name(name)
    base = HERE if name.startswith("adapters/video_depth_pose/") else HERE / "templates"
    path = local(base / name)
    require(pin and re.fullmatch("[0-9a-f]{40}", pin) and (ROOT / ".git").exists(),
            "说明模板缺失或变化，请核对修订号 " + name)
    data = render(name, git("show", pin + ":" + path.relative_to(ROOT).as_posix()))
    require(sha(data) == digest, "历史模板摘要不符 " + name)
    text_ok(data)
    return data


def render(name, data):
    data = data.replace(b"\r\n", b"\n")
    # ZIP-only links are shown as literal Markdown in the source tree.
    # Hash the rendered bytes, then check their targets in the finished archive.
    if name.endswith(".md"):
        data = re.sub(rb"`(\[[^\]\n`]+\]\([^()\n`]+\))`", rb"\1", data)
    return data


def load():
    data = local(HERE / "packages.json").read_bytes()
    config = json.loads(text_ok(data), object_pairs_hook=unique)
    return parse(config)


def parse(config):
    require(isinstance(config, dict) and isinstance(config["packages"], list) and config["packages"]
            and isinstance(config["bundles"], list), "清单结构无效")
    schema = config["schemaVersion"]
    require(type(schema) is int and schema in (1, 2) and config["repository"] == REPOSITORY
            and re.fullmatch("[0-9a-f]{40}", config["sourceCommit"]), "来源或清单版本无效")
    entries = {}
    for item in config["packages"] + config["bundles"]:
        require(isinstance(item, dict), "条目格式无效")
        key = item["id"]
        require(re.fullmatch(ID, key) and key not in entries and item["publish"] is False,
                "组件名无效、重复或开启了发布")
        if schema == 2:
            validate_declaration(item, "members" in item)
        else:
            require(not (V2_FIELDS | {"templates", "release", "releaseDocuments"}).intersection(item)
                    and item.get("status") != "release-candidate", "旧版清单含新格式字段")
        entries[key] = item
    for item in config["packages"]:
        require("members" not in item, "单项不允许添加合集成员")
        validate_item(item)
    for bundle in config["bundles"]:
        require("status" not in bundle and "inputs" not in bundle, "合集不能声明独立来源文件")
        validate_version(bundle)
        members = bundle["members"]
        require(isinstance(members, list) and len(set(members)) == len(members) >= 2
                and all(entries[k].get("status") == "preview" for k in members), "合集成员无效")
        require(not any("buildRules" in entries[k] for k in members),
                "本组件仅开放单独构建")
        if bundle.get("packageFormat", 1) == 1:
            require(all(entries[k].get("packageFormat", 1) == 1 for k in members),
                    "新格式组件请使用格式 2 合集")
    return config["sourceCommit"], entries


def git(*args, data=None):
    # Never lazy-fetch from a partial clone or redirect to another object database.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), *args],
                            input=data, capture_output=True, timeout=30, env=env)
    require(result.returncode == 0, "本地缺少锁定提交或 Git 读取失败，请使用完整克隆或对应的源码压缩包")
    return result.stdout


def inputs(commit, item):
    """Git reads committed bytes only. An exported tree must match all reviewed hashes."""
    commit = item.get("sourceCommit", commit)
    expected = item["inputs"]
    results = {}
    if (ROOT / ".git").exists():
        rows = git("ls-tree", "-rz", commit, "--", *expected).split(b"\0")
        objects = {}
        for row in filter(None, rows):
            meta, name = row.split(b"\t", 1)
            mode, kind, oid = meta.split()
            require(mode in (b"100644", b"100755") and kind == b"blob", "禁止链接或子模块")
            objects[name.decode()] = oid
        require(objects.keys() == expected.keys(), "提交缺少清单中的文件")
        raw = io.BytesIO(git("cat-file", "--batch", data=b"".join(o + b"\n" for o in objects.values())))
        for name, oid in objects.items():
            actual, kind, length = raw.readline().split()
            require(actual == oid and kind == b"blob" and int(length) <= LIMIT, "Git 对象异常")
            results[name] = raw.read(int(length))
            require(raw.read(1) == b"\n", "读取不完整")
    else:
        for name in expected:
            path = local(ROOT / name)
            require(path.is_file() and path.stat().st_size <= LIMIT, "源码包缺少文件或文件过大")
            data = path.read_bytes()
            # .gitattributes may have checked out PowerShell with CRLF.
            results[name] = data.replace(b"\r\n", b"\n") if name.endswith((".ps1", ".py")) else data
    for name, value in results.items():
        require(sha(value) == expected[name], "来源文件校验失败 " + name)
        text_ok(value)
    return results


def offline(data):
    """Remove repository navigation; retain task instructions, labels and examples."""
    lines = []
    for line in data.decode("utf-8-sig").splitlines():
        if line.startswith("[") and (" · " in line or line.startswith("[返回")):
            continue
        lines.append(LINK.sub(r"\1", line))
    return "\n".join(lines).strip() + "\n"


def metadata(commit, item, entry):
    legacy = item.get("packageFormat", 1) == 1
    recipe = {k: v for k, v in item.items() if k not in V2_FIELDS} if legacy else item
    result = dict(id=item["id"], type=item.get("type", "bundle"), version=item["version"],
                  revision=item["revision"], sourceRepository=REPOSITORY,
                  sourceCommit=item.get("sourceCommit", commit),
                  builderVersion=FORMAT1_BUILDER if legacy else item.get("buildRules", FORMAT2_DEFAULT),
                  recipeSHA256=sha(encode(recipe)), entry=entry,
                  status="preview", licenseStatus="pending", publish=False)
    if item.get("packageFormat") == 3:
        result.update(status=item["status"], licenseStatus=item["licenseStatus"], release=item["release"])
    if not legacy:
        result.update({k: item[k] for k in V2_FIELDS if k in item})
        if "templates" in item:
            result["templates"] = item["templates"]
    return result


def offline_guide(item, data, *, nested=False):
    """Pick reviewed usage sections from a pinned source guide, excluding development notes."""
    guide = offline(data)
    if "guideSections" not in item:
        return re.sub(r"(?m)^#", "##", guide) if nested else guide
    titles = item["guideSections"]
    require(item.get("buildRules") in ("1.4.0", "1.9.0") and isinstance(titles, list) and titles
            and all(isinstance(t, str) and t.strip() for t in titles) and len(set(titles)) == len(titles),
            "离线说明章节配置无效")
    sections = {}
    current = None
    fence = None
    prefix = "#" if nested else ""
    for line in guide.splitlines():
        # A sample may contain Markdown headings, even the selected title itself.
        if fence:
            if current is not None:
                current.append(line)
            closing = re.fullmatch(r" {0,3}(`+|~+)[ \t]*", line)
            if closing and closing[1].startswith(fence):
                fence = None
            continue
        marker = re.fullmatch(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
        heading = re.fullmatch(r" {0,3}(#{1,2})(?:[ \t]+(.*))?", line)
        if heading:
            current = None
            if heading[1] == "##":
                title = re.sub(r"[ \t]+#+[ \t]*$", "", heading[2] or "").strip()
                current = []
                sections.setdefault(title, []).append(current)
        elif current is not None:
            current.append(re.sub(r"^( {0,3})(#{3,6})(?=[ \t]|$)", r"\1" + prefix + r"\2", line))
    require(fence is None, "说明代码块未闭合")
    blocks = []
    for title in titles:
        matches = sections.get(title, [])
        body = "\n".join(matches[0]).strip() if len(matches) == 1 else ""
        require(body, "说明章节缺失、重复或为空")
        blocks.append(prefix + "## " + title + "\n\n" + body)
    old = item["entry"] if item["type"] == "jsx" else "AI_Skills/" + item["id"] + "/"
    new = PurePosixPath(old).name if item["type"] == "jsx" else item["id"] + "/"
    return "\n\n".join(blocks).replace("`" + old + "`", "`" + new + "`")


def component(commit, item):
    require(item.get("status") in ("preview", "release-candidate"), item.get("hold") or "暂不支持构建")
    source = inputs(commit, item)
    path = item["entry"]
    # Plugins carry a dedicated install guide and follow the Windows script policy.
    dedicated = item["type"] == "plugin" or item.get("profile") == "video-tool"
    guide = "" if dedicated else offline_guide(item, source.pop(item["documentation"]), nested=True)
    entry, files, start = profiles.assemble(item, source, require, text_ok, offline, template)
    files["CHANGELOG.md"] = (
        f"# {item['name']} · v{item['version']} r{item['revision']}\n\n"
        + item["changes"] + "\n").encode()
    meta = metadata(commit, item, entry)
    meta.update(name=item["name"], dependencies=item["dependencies"], inputs=item["inputs"])
    files["PACKAGE.json"] = encode(meta)
    files["THIRD_PARTY.md"] = ("# 来源及使用范围\n\n" + item["notice"] +
                               f"\n\n源码来自 {REPOSITORY} 的 `{meta['sourceCommit']}`，原始入口为 `{path}`。\n").encode()
    banner = "**本地候选，尚未完成独立宿主验收和对外授权核对。请勿转发。**"
    if item.get("packageFormat") == 3:
        import release_policy
        files.update(release_policy.documents(item))
        banner = ("**限制性授权。请核对原仓库发布清单，未获批准的副本仅供内部核验。**\n\n"
                  "[授权条款](LICENSE.txt) · [署名与声明](NOTICE.txt)")
        if item.get("releaseDocuments") == "recipe-sha256":
            guide = release_policy.usage(item, guide)
            banner += "\n\n" + item["notice"]
    files["README.md"] = (
        f"# {item['name']} · v{item['version']} r{item['revision']}\n\n"
        f"{banner}\n\n"
        f"[查看入口]({entry}) · [来源与使用范围](THIRD_PARTY.md) · [修订记录](CHANGELOG.md) · [构建记录](PACKAGE.json)\n\n"
        f"## 试用条件\n\n{'、'.join(item['dependencies'])}。\n\n{start}\n\n"
        + guide).encode()
    if item.get("packageFormat") == 3:
        release_policy.release_fields(meta, files)
        if item["type"] == "jsx":
            require(files["EXAMPLE.md"].strip(), "正式包缺少有效的离线练习")
    return files


def assemble(commit, entries, key):
    require(key in entries, "未登记的组件")
    item = entries[key]
    if "members" not in item:
        return component(commit, item)
    files = {}
    index = [f"# {key} · 本地候选合集", "", "授权及实际运行效果待验证，请勿转发。", ""]
    for member in item["members"]:
        part = entries[member]
        for name, data in component(commit, part).items():
            files[f"{member}/{name}"] = data
        index.append(f"- [{part['name']} v{part['version']}]({member}/README.md)")
    files["README.md"] = ("\n".join(index) + "\n").encode()
    meta = dict(metadata(commit, item, "README.md"), members=item["members"])
    if item.get("packageFormat") == 2:
        meta["memberCommits"] = {key: entries[key]["sourceCommit"] for key in item["members"]}
    files["PACKAGE.json"] = encode(meta)
    return files


def check_files(files):
    require(len(files) == len({n.lower() for n in files}), "包内路径冲突")
    require(sum(map(len, files.values())) <= LIMIT, "分发包超出大小限制")
    for name, data in files.items():
        package_path(name)
        text = text_ok(data)
        if name.endswith(".md"):
            require(text.count("](") == len(LINK.findall(text)), "链接格式异常")
            for link in LINK.finditer(text):
                if profiles.check_link(name, link[2], files, require, safe_name):
                    continue
                target = link[2].partition("#")[0]
                if target:
                    package_path(target)
                    rel = (PurePosixPath(name).parent / target).as_posix()
                    require(rel in files, f"包内链接缺少目标 {rel}")


def archive(commit, entries, key):
    files = assemble(commit, entries, key)
    check_files(files)
    item = entries[key]
    suffix = "release-candidate" if item.get("packageFormat") == 3 else "preview"
    folder = f"{REPOSITORY}-{key}-v{item['version']}-r{item['revision']}-{suffix}"
    safe_name(folder)
    files["checksums.sha256"] = "".join(
        f"{sha(data)}  {name}\n" for name, data in sorted(files.items())).encode()
    buf = io.BytesIO()
    # Fixed metadata and uncompressed entries make the result independent of zlib.
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as package:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(folder + "/" + name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            package.writestr(info, data)
    return folder, buf.getvalue(), files


def inspect_archive(payload, folder, files):
    # Only read reviewed names and sizes. Never use an archive-supplied extraction path.
    with zipfile.ZipFile(io.BytesIO(payload)) as package:
        require(package.namelist() == [f"{folder}/{n}" for n in sorted(files)], "包内文件表不一致")
        with tempfile.TemporaryDirectory(prefix="even-check-") as tmp:
            for name, data in files.items():
                package_path(name)
                info = package.getinfo(folder + "/" + name)
                require(info.file_size == len(data) and info.external_attr >> 16 == 0o100644
                        and info.compress_type == zipfile.ZIP_STORED, "压缩包成员异常")
                dest = Path(tmp) / name
                dest.parent.mkdir(exist_ok=True, parents=True)
                with dest.open("xb") as output:
                    output.write(package.read(info))
                require(dest.read_bytes() == data, "解包内容不匹配 " + name)


def verify(path, candidate):
    folder, expected, files = candidate
    require(not path.is_symlink() and path.is_file() and path.stat().st_size == len(expected),
            "文件不存在、重定向或长度不符")
    payload = path.read_bytes()
    require(payload == expected, "ZIP 与本地锁定来源重建的候选包不同")
    inspect_archive(payload, folder, files)
    return sha(payload)


def artifacts(candidate):
    folder, payload, files = candidate
    digest = sha(payload)
    report = dict(package=json.loads(files["PACKAGE.json"]), zipSHA256=digest, bytes=len(payload),
                  checks=["source-sha256", "paths", "links", "zip-roundtrip"],
                  hostTested=False, contents=sorted(files))
    return {
        OUT / "packages" / (folder + ".zip"): payload,
        OUT / "checksums" / (folder + ".sha256"): f"{digest}  {folder}.zip\n".encode(),
        OUT / "reports" / (folder + ".json"): encode(report)
    }


def save(candidate):
    folder, data, files = candidate
    inspect_archive(data, folder, files)
    outputs = artifacts(candidate)
    for path, content in outputs.items():
        local(path)
        if path.exists():
            require(path.is_file() and path.stat().st_size == len(content)
                    and path.read_bytes() == content, "同名产物已存在且内容不同，请核对版本与修订号")
    for path, content in outputs.items():
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with local(path).open("xb") as out:
                out.write(content)
        require(local(path).read_bytes() == content, "写入后复核失败")
    return next(iter(outputs))
