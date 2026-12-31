"""Common checks for independently installable skill folders."""
import re


def validate(item, require):
    key = item["id"]
    prefix = f"AI_Skills/{key}/"
    doc = item["documentation"]
    required = {prefix + "SKILL.md", prefix + "agents/openai.yaml", doc}
    files = item["inputs"].keys()
    require(item["type"] == "skill" and item["entry"] == prefix + "SKILL.md"
            and doc == f"docs/public/skills/{key}.md" and required <= files,
            "技能 ID、入口、界面或说明不匹配")
    require(all(p.startswith(prefix) for p in files - required), "技能目录外的输入")
    return {path.removeprefix(prefix) for path in files - required}


def standard(item, extras, require):
    require(item["id"] not in {"even-blender", "promote-creative-workflow", "photo-story",
                              "video-depth-pose", "xianxia-visual-director"},
            "此组件不能降级为普通技能")
    require(all(re.fullmatch(r"references/[a-z0-9_-]+\.md", n) for n in extras),
            "技能文件不在允许范围")


def assemble(item, source, require, text_ok):
    key = item["id"]
    entry = f"{key}/SKILL.md"
    files = {name.removeprefix("AI_Skills/"): data for name, data in source.items()}
    require(re.search(r"(?m)^name:\s*" + key + r"\s*$", text_ok(files[entry])), "技能 ID 不符")
    require("allow_implicit_invocation: false" in text_ok(files[f"{key}/agents/openai.yaml"]),
            "需保留显式调用策略")
    start = (f"将 `{key}/` 整个目录复制到测试项目支持的技能搜索路径，例如 `.agents/skills/`。"
             f"已有同名目录时请停止并另选新项目。刷新会话，核对来源后手动输入 `$"+key+"` 和下方示例。"
             "结束试用时只移出本次复制的目录。")
    return entry, files, start
