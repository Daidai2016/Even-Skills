"""Additional offline commands. No remote or publication actions."""
import candidate as kit
import delivery
import history
import readiness
import registration


def register(commands):
    init = commands.add_parser("init", help="创建未登记的本地组件草稿")
    init.add_argument("kind", choices=sorted(registration.TYPES))
    init.add_argument("id")
    for name, help_text in (("inspect", "核对草稿指定的 Git 文件"), ("prepare", "生成本地交付预演副本"),
                            ("readiness", "检查送审条件"), ("history", "核对本地历史版本")):
        sub = commands.add_parser(name, help=help_text)
        sub.add_argument("id", nargs="?" if name in ("readiness", "history") else None)
    sub = commands.add_parser("evidence", help="绑定当前验收记录与本地脱敏证据")
    sub.add_argument("id")
    sub.add_argument("stage", choices=readiness.PROOF)
    sub.add_argument("--record", required=True, help="readiness 显示的最新记录 SHA-256")
    commands.add_parser("release-plan", help="写入本地预演报告，不发布")


def execute(args, commit, entries):
    key = getattr(args, "id", None)
    if args.action == "init":
        print("本地草稿", registration.init(entries, args.kind, key))
    elif args.action == "inspect":
        print("登记预检", registration.inspect(entries, key))
    elif args.action == "prepare":
        print("本地预演，禁止转发", delivery.prepare(commit, entries, key))
    elif args.action == "readiness":
        print(kit.encode(readiness.collect(commit, entries, key)).decode())
    elif args.action == "history":
        print(kit.encode(history.collect(commit, entries, key)).decode())
    elif args.action == "evidence":
        kit.require(key in entries, "未知组件")
        row, = readiness.collect(commit, entries, key)
        print("本地证据", readiness.evidence(row, args.stage, args.record))
    elif args.action == "release-plan":
        print("本地计划，未发布", delivery.plan(commit, entries))
    else:
        return False
    return True
