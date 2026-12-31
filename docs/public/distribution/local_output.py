"""Local output helpers for draft inspection and rehearsal. No external paths."""
import json
import os
from pathlib import Path
import re
import tempfile

import candidate as kit


def identifier(key):
    kit.require(len(key) <= 64 and re.fullmatch(kit.ID, key), "组件 ID 无效")
    kit.safe_name(key)
    kit.text_ok(key.encode())
    return key


def read_json(path, limit=65536):
    kit.require(kit.local(path).is_file() and path.stat().st_size <= limit, "缺少或无效的本地记录")
    return json.loads(kit.text_ok(path.read_bytes()), object_pairs_hook=kit.unique)


def create(folder, files, repeat=False):
    kit.local(folder)
    if folder.exists():
        kit.require(repeat and folder.is_dir() and {p.name for p in folder.iterdir()} == set(files),
                    "目录已存在或文件清单变化，保留原件")
        for name, data in files.items():
            path = kit.local(folder / name)
            kit.require(path.is_file() and path.stat().st_size == len(data) and path.read_bytes() == data,
                        "同名文件不一致，保留原件")
        return folder
    folder.mkdir(parents=True)
    for name, data in files.items():
        with kit.local(folder / name).open("xb") as out:
            out.write(data)
    return folder


def refresh(folder, files):
    """Only replace previously generated, unedited reports."""
    kit.local(folder).mkdir(exist_ok=True, parents=True)
    stamp = kit.local(folder / ".generated.json")
    prior = read_json(stamp) if stamp.exists() else {}
    hashes = {k: kit.sha(v) for k, v in files.items()}
    for name, digest in hashes.items():
        path = kit.local(folder / name)
        if path.exists():
            kit.require(path.is_file() and path.stat().st_size <= kit.LIMIT
                        and kit.sha(path.read_bytes()) in (prior.get(name), digest),
                        "报告有人工修改，保留原件并停止刷新")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        for name, data in {**files, stamp.name: kit.encode(hashes)}.items():
            path = kit.local(folder / name)
            if not path.exists() or path.read_bytes() != data:
                work = Path(tmp) / name
                work.write_bytes(data)
                os.replace(work, path)
    return folder
