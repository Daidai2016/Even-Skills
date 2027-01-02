"""Build local candidate packages, never install or publish."""
import argparse
from pathlib import Path
import sys
import subprocess
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate as kit
import acceptance
import rehearsal
import governance
import versions


def show(entries):
    print(f"{kit.REPOSITORY} · 分发工具 {kit.VERSION} · 仅本地候选")
    for key, item in entries.items():
        if "members" in item:
            print(f"合集    {key}    " + ", ".join(item["members"]))
        elif item["hold"]:
            print(f"暂缓    {key}    {item['hold']}")
        else:
            note = "限制性条款，须单独核对审批" if item.get("packageFormat") == 3 else "授权待核"
            print(f"可构建  {key}    {item['name']} v{item['version']} · {note}")


def parser():
    cli = argparse.ArgumentParser(description="本地构建与验证，不会安装组件或上传文件")
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("list", help="列出候选和暂缓原因")
    commands.add_parser("check", help="在内存生成并在临时目录复核全部候选")
    for action in ("build", "bundle", "verify", "report"):
        sub = commands.add_parser(action)
        sub.add_argument("id", help="组件或合集 ID")
        if action == "verify":
            sub.add_argument("path", type=Path, nargs="?", help="可选的 ZIP 文件路径")
    acceptance.register(commands)
    rehearsal.register(commands)
    governance.register(commands)
    cli.distribution_commands = tuple(commands.choices)
    return cli


def execute(args, commit, entries):
    if args.action in governance.ACTIONS:
        return governance.execute(args, commit, entries, parser)
    if rehearsal.execute(args, commit, entries):
        return
    action = args.action
    if action in {"preflight", "status", "audit", "record", "catalog"}:
        return acceptance.execute(args, commit, entries)
    if action == "list":
        show(entries)
        return
    if action == "check":
        for key, item in entries.items():
            if item.get("hold"):
                print("暂缓", key, item["hold"])
                continue
            folder, payload, files = kit.archive(commit, entries, key)
            kit.inspect_archive(payload, folder, files)
            print("通过", key, len(files), "个文件")
        return
    key = args.id
    kit.require(key in entries, "未登记的 ID，请用 list 查看")
    if action in ("build", "bundle"):
        kit.require(("members" in entries[key]) == (action == "bundle"), "请区分单项 build 和合集 bundle")
    candidate = kit.archive(commit, entries, key)
    if action in ("build", "bundle"):
        pin = versions.current(entries, key)["history"][versions.label(entries[key])]
        versions.verify(candidate, pin)
        print("本地候选", kit.save(candidate))
    elif action == "verify":
        path = args.path or kit.local(next(iter(kit.artifacts(candidate))))
        print("校验通过 SHA-256", kit.verify(path, candidate))
    elif action == "report":
        outputs = kit.artifacts(candidate)
        for path, data in outputs.items():
            kit.require(kit.local(path).is_file() and path.stat().st_size == len(data)
                        and path.read_bytes() == data, "请先构建并核实产物、校验值与报告")
        print(list(outputs.values())[-1].decode())


def main(argv):
    cli = parser()
    commit, entries = kit.load()
    if argv:
        execute(cli.parse_args(argv), commit, entries)
        return
    show(entries)
    print("\n1 检查全部候选   2 构建单项   3 构建合集   4 验证 ZIP   5 查看报告   6 输出位置\n7 查看验收状态   8 完整审计   9 生成本地目录   0 退出")
    choice = input("输入序号，回车退出 > ").strip()
    if choice in ("", "0"):
        return
    if choice == "6":
        print(kit.local(kit.OUT))
        return
    if choice in ("7", "8", "9"):
        execute(cli.parse_args([{"7": "status", "8": "audit", "9": "catalog"}[choice]]), commit, entries)
        return
    options = {"1": "check", "2": "build", "3": "bundle", "4": "verify", "5": "report"}
    kit.require(choice in options, "序号无效")
    argv = [options[choice]]
    if choice != "1":
        key = input("输入上表 ID，回车取消 > ").strip()
        if not key:
            return
        argv.append(key)
    execute(cli.parse_args(argv), commit, entries)


def run(argv):
    try:
        main(argv)
    except (KeyboardInterrupt, EOFError):
        sys.exit("已取消")
    except (OSError, KeyError, TypeError, AttributeError, RuntimeError, ValueError,
            subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        sys.exit("未完成：" + str(exc))


if __name__ == "__main__":
    run(sys.argv[1:])
