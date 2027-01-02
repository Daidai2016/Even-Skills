"""Build a local rehearsal directory. Keep the original ZIP byte-identical."""
import candidate as kit
import verify_delivery
from local_output import create, read_json, refresh
import readiness


def guide(item, entries, meta, stem, digest):
    examples = read_json(kit.HERE / "templates" / "delivery.json")
    parts = [entries[k] for k in item.get("members", [item["id"]])]
    kit.require(all(p["id"] in examples for p in parts), "缺少组件场景和示例模板")

    def values(*fields):
        return "、".join(dict.fromkeys(x for part in parts for field in fields for x in part.get(field, [])))

    def text(index):
        return "\n\n".join(p["id"] + " · " + examples[p["id"]][index] for p in parts)

    setup = {"skill": "按包内 README.md 复制完整技能目录至隔离测试项目，刷新会话后手动调用。",
             "plugin": "按 INSTALL.md 在空白测试项目加载整个插件，先排除同名插件与技能。",
             "jsx": "先打开文档副本，通过宿主的脚本菜单选择指定 JSX，勿加入启动项。",
             "bundle": "按根目录 README.md 逐个查看成员说明，分开验证各入口。"}
    steps = setup[meta["type"]]
    if item.get("profile") == "video-tool":
        steps = "先按 INSTALL.md 与 MODELS.md 核对独立环境和自备权重，使用新的空输出目录。"
    checks = (f"先独立确认校验器及摘要的可信来源。随附文件只能帮助查错，无法证明作者身份。\n\n"
              f"```sh\npython -IB verify_delivery.py {stem}.zip --checksum {stem}.sha256\n```\n\n"
              f"也可用 `--sha256` 加独立取得的摘要替换 `--checksum` 和文件名。本地摘要 `{digest}`。")
    sections = [
        ("适用场景", text(0)), ("版本与入口", f"v{meta['version']} r{meta['revision']} · `{meta['entry']}`"),
        ("宿主要求", values("runtime")), ("依赖", values("dependencies", "optionalDependencies")),
        ("完整性验证", checks), ("安装与试用", "通过验证后才可在空目录解压。" + steps),
        ("最小练习", text(1)), ("权限与风险", values("permissions", "sideEffects", "conflicts")),
        ("更新", "保留旧版，按修订号分目录测试。不得覆盖同名文件。"),
        ("移除与恢复", "退出测试会话，移除本次加载的副本。已写文件或文档改动需从备份恢复。"),
        ("已知限制", "宿主效果、人工质量与再分发许可须另行核实。请查看各组件的 THIRD_PARTY.md。"),
        ("来源与变更", f"{kit.REPOSITORY} · `{meta['sourceCommit']}`。详见包内 PACKAGE.json 和组件 CHANGELOG.md。")]
    body = f"# {item['id']} · 本地交付预演\n\n**仅供内部核验，禁止转发，未授权发布。**\n"
    return (body + "".join(f"\n## {title}\n\n{detail}\n" for title, detail in sections)).encode()


def directory(item):
    return kit.local(kit.OUT / "deliveries" / item["id"] / f"v{item['version']}-r{item['revision']}")


def payloads(entries, row):
    kit.require(row["state"] == "current" and row["readiness"] in
                ("verified", "testing", "review-required", "ready-for-review")
                and not any(i.endswith(("-failed", "-future", "-evidence")) for i in row["blockers"]),
                "仅允许完整、未撤回且无验收异常的本地候选")
    item = entries[row["id"]]
    name = row["file"]
    stem = name[:-4]
    data = verify_delivery.read(kit.local(kit.OUT / "packages" / name), verify_delivery.MAX_BYTES)
    digest = row["identity"]["zipSHA256"]
    kit.require(kit.sha(data) == digest, "候选已变化")
    meta = verify_delivery.inspect(data, stem)
    # Existing handoff manifests bind the exact standalone verifier bytes.
    verifier = "verify_delivery.py" if meta.get("packageFormat") == 3 else "legacy/verify_delivery.py"
    files = {name: data, stem + ".sha256": f"{digest}  {name}\n".encode(),
             "verify_delivery.py": kit.local(kit.HERE / verifier).read_bytes().replace(b"\r\n", b"\n"),
             "README.md": guide(item, entries, meta, stem, digest)}
    files["DELIVERY.json"] = kit.encode(dict(schemaVersion=2 if meta.get("packageFormat") == 3 else 1,
                                          publish=False, status=meta["status"],
                                          identity=row["identity"], files={n: kit.sha(b) for n, b in files.items()}))
    return files


def prepare(commit, entries, key):
    kit.require(key in entries, "未登记的组件")
    for member in entries[key].get("members", []):
        payloads(entries, readiness.collect(commit, entries, member)[0])
    row, = readiness.collect(commit, entries, key)
    files = payloads(entries, row)
    return create(directory(entries[key]), files, repeat=True)


def plan(commit, entries):
    rows = readiness.collect(commit, entries)
    summary, blockers, files = [], ["# 尚待处理", ""], {}
    lines = ["# 本地交付预演", "", "**发布关闭，禁止对外发送。文件列表为预计内容，不代表已交付。**", ""]
    for row in rows:
        key = row["id"]
        item = entries[key]
        issues = list(row["blockers"])
        identity = row["identity"]
        change = item.get("changes") or item.get("hold") or "合集成员 " + "、".join(item.get("members", []))
        try:
            kit.require(all(k in files for k in item.get("members", [])), "成员缺件")
            package = payloads(entries, row)
            dest = directory(item)
            if dest.exists():
                create(dest, package, repeat=True)
            files[key] = {n: kit.sha(b) for n, b in package.items()}
        except readiness.ERRORS:
            issues.append("delivery-unavailable")
        summary.append(dict(id=key, identity=identity, readiness=row["readiness"], risk=row.get("risk"),
                            blockers=issues, validation=row["validation"], change=change))
        lines.extend([f"## {key} · {row['readiness']}", "",
                      f"版本 {identity['version'] or '—'} / r{identity['revision'] or '—'} · 风险 {row.get('risk', '—')}",
                      "", change, ""])
        if issues:
            blockers.append("- " + key + "　" + "、".join(issues))
    review = [r["id"] for r in summary if not r["blockers"] and r["readiness"] == "ready-for-review"]
    lines += ["## 可提交人工复核", "", "、".join(review) or "暂无", ""]
    data = dict(repository=kit.REPOSITORY, publish=False, candidates=review, components=summary)
    return refresh(kit.OUT / "release-plan", {"PLAN.md": "\n".join(lines).encode(),
                    "PLAN.json": kit.encode(data), "BLOCKERS.md": ("\n".join(blockers) + "\n").encode(),
                    "FILES.json": kit.encode(dict(publish=False, files=files))})
