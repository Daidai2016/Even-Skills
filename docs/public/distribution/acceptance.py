"""Local evidence only. No installation, network, registry or release operations."""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import candidate as kit
import host_review
from local_output import identifier, refresh

STAGES = ("structure", "simulation", "host", "manualReview", "licenseReview")
LABELS = {"current": "有效", "blocked": "受限", "missing": "未构建", "partial": "缺件",
          "damaged": "损坏", "invalid": "来源或记录异常"}
RESULTS = {"passed": "通过", "failed": "失败", "pending": "待验"}


def binding(item, candidate=None):
    return dict(repository=kit.REPOSITORY, componentId=item["id"], version=item.get("version"),
                revision=item.get("revision"), sourceCommit=item.get("sourceCommit"),
                recipeSHA256=kit.sha(kit.encode(item)),
                zipSHA256=kit.sha(candidate[1]) if candidate else None)


def directory(identity):
    kit.require(re.fullmatch(kit.ID, identity["componentId"]), "组件名无效")
    root = kit.local(kit.OUT / "validations" / identity["componentId"] / kit.sha(kit.encode(identity)))
    # Leave room for the timestamp, digest and proof attachments without renaming C4 files.
    return kit.extended(root) if len(str(root)) > 155 else root


def latest_records(identity, *, unused_ref=None):
    root = directory(identity)
    latest = {}
    used = set()
    if root.exists():
        kit.require(root.is_dir(), "验收目录冲突")
        for path in sorted(root.glob("*.json")):
            kit.require(kit.local(path).is_file() and path.stat().st_size <= 8192, "无效验收文件")
            raw = path.read_bytes()
            obj = json.loads(raw, object_pairs_hook=kit.unique)
            kit.require(path.name == obj["testedAt"].replace(":", "") + "-" + kit.sha(raw) + ".json"
                        and obj["identity"] == identity and obj["stage"] in STAGES
                        and obj["result"] in RESULTS, "验收记录身份或内容变化")
            datetime.strptime(obj["testedAt"], "%Y-%m-%dT%H:%M:%S.%fZ")
            fields = {"identity", "stage", "result", "evidence", "testedAt"}
            kit.require(set(obj) in (fields, fields | {"reviewBinding"})
                        and re.fullmatch(r"[a-z][a-z0-9-]{1,47}", obj["evidence"]), "证据编号无效")
            stage = obj["stage"]
            ref = obj["evidence"]
            if "reviewBinding" in obj:
                kit.require(stage in ("host", "manualReview", "licenseReview") and obj["result"] == "passed"
                            and isinstance(obj["reviewBinding"], dict) and ref not in used,
                            "专项证据重复或关联无效")
            used.add(ref)
            kit.require(stage not in latest or latest[stage]["testedAt"] < obj["testedAt"],
                        "同一阶段出现冲突时间")
            latest[stage] = dict(obj, recordSHA256=kit.sha(raw))
    kit.require(unused_ref not in used, "证据编号已登记，请为本次复核使用新编号")
    return latest


def read_records(identity):
    latest = latest_records(identity)
    return {stage: latest.get(stage, {}).get("result", "pending") for stage in STAGES}


def record(row, stage, result, evidence):
    identity = row["identity"]
    kit.require(row["state"] == "current" or row.get("auditOnly"), "无有效候选或专项检查")
    kit.require(stage in STAGES and result in RESULTS, "验收阶段或结论无效")
    kit.require(re.fullmatch(r"[a-z][a-z0-9-]{1,47}", evidence), "只接受简短脱敏证据编号")
    identifier(evidence)  # The same value must be usable as a proof directory.
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    obj = dict(identity=identity, stage=stage, result=result, evidence=evidence, testedAt=now)
    if result == "passed" and stage in ("host", "manualReview", "licenseReview") and host_review.enrolled(row["id"]):
        import readiness
        commit, entries = kit.load()
        current = readiness.collect(commit, entries, row["id"])[0]
        kit.require(current["identity"] == identity, "候选已经变化")
        obj["reviewBinding"] = host_review.link(entries, current, stage)
        latest_records(identity, unused_ref=evidence)
    raw = kit.encode(obj)
    root = directory(identity)
    root.mkdir(parents=True, exist_ok=True)
    path = root / (now.replace(":", "") + "-" + kit.sha(raw) + ".json")
    with kit.local(path).open("xb") as out:
        out.write(raw)


def evaluate(commit, entries, key):
    item = entries[key]
    row = dict(id=key, publish=False, hold=item.get("hold", ""), auditOnly=False,
               risk=item.get("riskLevel", "unclassified"), file=None)
    if item.get("hold"):
        row.update(state="blocked", identity=binding(item))
        if not kit.SKILLS and key == kit.profiles.photoshop.BATCH and "buildRules" in item:
            row["audit"] = kit.profiles.photoshop.audit_batch(item, kit.require, kit.inputs, kit.template)
            row["auditOnly"] = True
    else:
        candidate = kit.archive(commit, entries, key)
        kit.inspect_archive(candidate[1], candidate[0], candidate[2])
        outputs = kit.artifacts(candidate)
        present = 0
        state = "current"
        for path, data in outputs.items():
            if kit.local(path).exists():
                present += 1
                if not path.is_file() or path.stat().st_size != len(data) or path.read_bytes() != data:
                    state = "damaged"
        if state == "current" and present != len(outputs):
            state = "partial" if present else "missing"
        row.update(state=state, file=next(iter(outputs)).name, identity=binding(item, candidate))
    row["validation"] = (read_records(row["identity"]) if row["state"] == "current" or row["auditOnly"]
                         else dict.fromkeys(STAGES, "pending"))
    return row


def collect(commit, entries):
    rows = []
    for key in entries:
        try:
            rows.append(evaluate(commit, entries, key))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, subprocess.SubprocessError):
            rows.append(dict(id=key, state="invalid", publish=False, file=None,
                             identity=binding(entries[key]), validation=dict.fromkeys(STAGES, "pending")))
    return rows


def history(rows):
    known = {r["file"] for r in rows}
    result = []
    folder = kit.local(kit.OUT / "packages")
    for f in sorted(folder.glob("*.zip")):
        if f.name in known:
            continue
        # List only recognized public identifiers. Do not export arbitrary local names.
        for r in rows:
            info = r["identity"]
            pattern = re.escape(kit.REPOSITORY + "-" + r["id"]) + r"-v([0-9.]+)-r([0-9]+)-(?:preview|release-candidate)\.zip"
            match = re.fullmatch(pattern, f.name)
            if match and kit.local(f).is_file():
                older = (info["version"] == match[1] and info["revision"]
                         and int(match[2]) < info["revision"])
                result.append(dict(file=f.name, state="superseded" if older else "other"))
                break
    return result


def markdown(data):
    lines = ["# 本地候选目录", "", "所有条目关闭发布。验收结果取自当前摘要的本地记录，不能作为发布授权。",
             "", "| 组件 | 版本 | 文件 | 结构 | 模拟 | 宿主 | 人工 | 授权 |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in data["components"]:
        i = row["identity"]
        version = str(i["version"] or "—") + (f' r{i["revision"]}' if i["revision"] else "")
        cells = [row["id"], version, LABELS[row["state"]]]
        cells.extend(RESULTS[row["validation"][stage]] for stage in STAGES)
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["", "## 受限说明", ""])
    lines.extend("- " + r["id"] + "　" + r["hold"] for r in data["components"] if r.get("hold"))
    lines.extend(["", "## 其他修订（不作为有效候选）", ""])
    lines.extend("- " + h["file"] + ("　已替代" if h["state"] == "superseded" else "　未登记")
                 for h in data["history"])
    return ("\n".join(lines) + "\n").encode()


def catalog(rows):
    data = dict(repository=kit.REPOSITORY, publish=False, components=rows, history=history(rows))
    return refresh(kit.OUT / "catalog", {"index.json": kit.encode(data), "INDEX.md": markdown(data)})


def preflight(item, options):
    info = {k: item[k] for k in (*kit.RUNTIME_FIELDS, "runtime", "dependencies", "optionalDependencies",
                                 "permissions", "conflicts", "sideEffects", "hold") if k in item}
    info.update(id=item["id"], publish=False, hostTested=False)
    if item.get("profile") == "video-tool" and item.get("buildRules") == "1.3.0":
        kit.require(bool(options.depth_model) == bool(options.pose_model), "请同时指定两种模型")
        if options.depth_model:
            name = "adapters/video_depth_pose/check_environment.py"
            kit.template(name, item["templates"][name])
            from adapters.video_depth_pose import check_environment
            req = "AI_Skills/video-depth-pose/scripts/requirements.txt"
            path = kit.local(kit.ROOT / req)
            kit.require(kit.sha(path.read_bytes()) == item["inputs"][req], "依赖清单不符")
            options.depth_model = Path(options.depth_model)
            options.pose_model = Path(options.pose_model)
            options.device = "auto"
            info["environment"] = check_environment.inspect_environment(options, path)
        else:
            kit.require(not options.keep_audio, "检查音频依赖请同时指定模型")
            info["environment"] = "未提供模型路径，仅列运行条件"
    else:
        kit.require(not (options.depth_model or options.pose_model or options.keep_audio), "该组件不接受视频参数")
    print(kit.encode(info).decode())
    if isinstance(info.get("environment"), dict):
        kit.require(info["environment"]["ready"], "运行条件不完整")


def register(commands):
    for name, help_text in [("preflight", "列出运行条件或预检视频模型"),
                            ("status", "查看当前产物及验收状态"), ("audit", "检查产物完整性与风险"),
                            ("catalog", "生成本地 JSON 和 Markdown 目录"), ("record", "追加本地验收记录")]:
        p = commands.add_parser(name, help=help_text)
        if name in ("preflight", "record"):
            p.add_argument("id")
        elif name != "catalog":
            p.add_argument("id", nargs="?")
        if name == "preflight":
            p.add_argument("--depth-model")
            p.add_argument("--pose-model")
            p.add_argument("--keep-audio", action="store_true")
        if name == "audit":
            p.add_argument("--record", action="store_true", help="仅记录实际完成的结构检查")
        if name == "record":
            p.add_argument("stage", choices=STAGES[1:])
            p.add_argument("result", choices=list(RESULTS))
            p.add_argument("--evidence", required=True)


def execute(args, commit, entries):
    key = getattr(args, "id", None)
    if key:
        kit.require(key in entries, "未知组件")
    if args.action == "preflight":
        return preflight(entries[key], args)
    rows = [evaluate(commit, entries, key)] if key else collect(commit, entries)
    if args.action == "record":
        record(rows[0], args.stage, args.result, args.evidence)
        print("已追加本地记录，未改变发布状态")
    elif args.action == "catalog":
        print("本地目录", catalog(rows))
    else:
        for row in rows:
            if args.action == "audit" and args.record and (row["state"] == "current" or row["auditOnly"]):
                record(row, "structure", "passed", "local-audit")
                row["validation"]["structure"] = "passed"
            print(kit.encode(row).decode() if key else row["id"] + "　" + LABELS[row["state"]]
                  + "　" + " ".join(RESULTS[row["validation"][k]] for k in STAGES))
        if args.action == "audit":
            kit.require(all(row["state"] in ("current", "blocked") for row in rows), "存在缺件或异常")
