"""Explicit issuer review for two original singles. Strict checks stay independent."""
import candidate as kit
import host_review
import provenance
import rights
import rights_profile
import standards
from verify_delivery import release_fields

POLICY = "original-restricted"
CONTRACT = "7f0fcfb3e8e7eebe808874043a2b8b73f2562e741517fb8b7823a3ab7b7da528"


def contract():
    pair = [standards.config("contracts/release-" + name + "-v1") for name in ("policy", "approval")]
    kit.require(kit.sha(kit.encode(pair)) == CONTRACT, "发布规则或人工审批要求发生变化")
    return pair


def recipe(item):
    policy, _ = contract()
    info = item["release"]
    kit.require(item.get("releaseDocuments", "source-commit") in ("source-commit", "recipe-sha256"),
                "授权文件来源不支持")
    release_fields(dict(item, sourceRepository=kit.REPOSITORY, builderVersion=item["buildRules"]))
    kit.require([item["id"], item["profile"], info["model"]] == policy["targets"][kit.REPOSITORY]
                and info["contractSHA256"] == rights_profile.CONTRACT
                and all(rights_profile.meaningful(info[k]) for k in ("author", "attribution"))
                and all(x not in item["notice"] for x in ("待核", "待确认", "待填写", "尚未完成")),
                "未列入限制性发布范围或公开声明未定稿")
    return info


def usage(item, guide):
    """Drop only the development status banner, retaining the pinned instructions."""
    title, body = guide.split("\n\n", 1)
    if item["type"] == "skill":
        lines = body.splitlines()
        labels = ("开发状态", "已登记候选", "历史记录", "授权状态", "分享限制")
        kit.require(len(lines) > len(labels) and not lines[len(labels)]
                    and all(lines[i].startswith("- **" + label + "**") for i, label in enumerate(labels)),
                    "技能说明首段发生变化，请复核")
        body = "\n".join(lines[len(labels) + 1:])
    else:
        status, body = body.split("\n\n", 1)
        kit.require(status == "本页使用 V03 开发版。仅供本地验证，授权待核，禁止转发脚本或试用包。",
                    "脚本说明首段发生变化，请复核")
    return title + "\n\n" + body


def documents(item, *, committed=False):
    """Never fall back from a missing source-commit document to a local file."""
    info = recipe(item)
    base = kit.HERE.relative_to(kit.ROOT).as_posix()
    prefix = f"{base}/licenses/{item['id']}/{info['termsVersion']}/"
    inputs = {prefix + "LICENSE.txt": info["termsSHA256"], prefix + "NOTICE.txt": info["noticeSHA256"]}
    if item.get("releaseDocuments") != "recipe-sha256":
        source = kit.inputs(item["sourceCommit"], {"inputs": inputs})
    elif committed:
        kit.require((kit.ROOT / ".git").exists(), "审批须在完整克隆核对已提交的候选配方与声明")
        ref = f"v{item['version']}-r{item['revision']}"
        path = f"{base}/recipes/{item['id']}/{ref}.json"
        # Resolve HEAD once for all three blobs. A concurrent update must not mix revisions.
        inputs[path] = kit.sha(kit.encode(item))
        source = kit.inputs("HEAD", {"inputs": inputs})
    else:
        source = {}
        for name, digest in inputs.items():
            path = kit.local(kit.ROOT / name)
            kit.require(path.is_file() and path.stat().st_size <= kit.LIMIT, "候选声明缺失或过大")
            raw = path.read_bytes()
            kit.require(kit.sha(raw) == digest, "候选声明与配方摘要不一致")
            kit.text_ok(raw)
            source[name] = raw
    return {name: source[prefix + name] for name in item["licenseFiles"]}


def assess(entries, key, origin=None, files=None):
    item = entries[key]
    kit.require(item.get("packageFormat") == 3 and host_review.enrolled(key), "须使用已登记专项验收的正式格式")
    info = recipe(item)
    report = rights.status(entries, key)
    origin = provenance.assess(entries, key) if origin is None else origin
    source = origin["source"]
    # Require both independent sets in full, including the local REVIEW.json.
    expected = sorted("rights-" + prefix + use + "-restricted"
                      for prefix in ("", "local-") for use in rights.USES)
    limited = report.get("limited", {})
    kit.require(sorted(report["blockers"]) == sorted(origin["blockers"]) == expected
                and limited.get("state") == "scope-verified" and not limited["blockers"]
                and report["summary"]["evidence"] and source["rights"] == report["summary"]
                and all(info[k] == limited[k] for k in ("model", "contractSHA256", "termsSHA256", "validUntil"))
                and all(info[k] == source[k] for k in ("author", "attribution")),
                "发行权限、六项用途、来源、署名或条款证据不符")
    if files is None:
        files = kit.archive(item["sourceCommit"], entries, key)[2]
    kit.require(set(contract()[0]["requiredFiles"]) <= files.keys(), "授权文件不完整")
    if item.get("releaseDocuments") == "recipe-sha256":
        for name, raw in documents(item, committed=True).items():
            kit.require(raw == files[name], "已提交声明与受验原包不符")
    release_fields(dict(item, sourceRepository=kit.REPOSITORY, builderVersion=item["buildRules"]), files)
    return dict(policy=POLICY, policySHA256=CONTRACT, strictBlockers=expected,
                release=info, scope=limited, review=report["summary"], publish=False)
