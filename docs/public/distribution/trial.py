"""Offline rehearsal. Trust the pinned rebuild, never an archive extraction path."""
from pathlib import PurePosixPath

import candidate as kit
import delivery
from local_output import create, read_json
import standards
import test_session
import verify_handoff


def handoff(entries, row):
    item = entries[row["id"]]
    expected = delivery.payloads(entries, row)
    folder = delivery.directory(item)
    digest = kit.sha(expected["DELIVERY.json"])
    meta = verify_handoff.verify(folder, digest)
    return dict(manifestSHA256=digest, entry=meta["entry"],
                files={k: kit.sha(v) for k, v in expected.items()})


def checked_files(commit, entries, row):
    key = row["id"]
    data = handoff(entries, row)
    stem, payload, files = kit.archive(commit, entries, key)
    kit.require(kit.sha(payload) == row["identity"]["zipSHA256"], "来源发生变化")
    # A byte-identical delivery permits materializing only trusted, reviewed paths.
    kit.check_files(files)
    kit.require(data["entry"] in files, "入口缺失")
    return data, files


def start(commit, entries, rows, key):
    row = rows[key]
    plan = standards.plan(entries, key)
    kit.require(not plan["restricted"], "此项暂缓试用")
    for m in entries[key].get("members", []):
        kit.require(not standards.risk(entries, m)["restricted"], "成员不可试用")
        handoff(entries, rows[m])
    receipt, files = checked_files(commit, entries, row)
    result = dict(identity=row["identity"], manifestSHA256=receipt["manifestSHA256"],
                  policySHA256=plan["policySHA256"], structure="passed", hostTested=False, publish=False)
    lines = [f"# {key} · 隔离试用", "", "已完成离线结构核对，未安装或运行任何组件。",
             "只用授权样例副本。实际执行须单独确认。", "",
             "入口 package/" + receipt["entry"], "", "先阅读 package/README.md。", ""]
    lines += ["- " + text for text in plan["checks"].values()]
    folder = create(standards.output("trials", key, test_session.new_id()),
                    {"TRIAL.md": ("\n".join(lines) + "\n").encode(), "RESULT.json": kit.encode(result)})
    for name in ("sample", "output", "logs", "package"):
        kit.local(folder / name).mkdir()
    for name, data in files.items():
        kit.package_path(name)
        path = kit.local(folder / "package" / name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with kit.local(path).open("xb") as out:
            out.write(data)
        kit.require(kit.local(path).read_bytes() == data, "试用文件写入失败")
    return folder


def status(row, plan, receipt, hashes):
    path = test_session.current(standards.output("trials", row["id"]))
    if path is None:
        return dict(state="missing")
    result = read_json(path / "RESULT.json")
    expected = dict(identity=row["identity"], manifestSHA256=receipt["manifestSHA256"],
                    policySHA256=plan["policySHA256"], structure="passed", hostTested=False, publish=False)
    if kit.encode(result) != kit.encode(expected):
        return dict(state="stale")
    package = kit.local(path / "package")
    directories = {p.as_posix() for n in hashes for p in PurePosixPath(n).parents}
    seen = set()
    for rel in directories:
        for f in kit.local(package / rel).iterdir():
            name = f.relative_to(package).as_posix()
            if kit.local(f).is_dir():
                kit.require(name in directories, "试用包出现额外目录")
            else:
                kit.require(name in hashes and f.is_file() and f.stat().st_size <= kit.LIMIT
                            and kit.sha(f.read_bytes()) == hashes[name], "试用包内容已改变")
                seen.add(name)
    kit.require(seen == set(hashes), "试用包缺少文件")
    return dict(state="verified", session=path.name, digest=kit.sha(kit.encode(result)))
