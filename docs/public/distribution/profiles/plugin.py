"""Build an isolated plugin payload, never a marketplace or an installed copy."""
import json
import re
from . import visual_plugin, workflow_plugin

TYPES = {module.ID: module for module in (visual_plugin, workflow_plugin)}
META = ".codex-plugin/plugin.json"


def is_manifest(name, source):
    prefix = "plugins/" if source else ""
    return any(name == prefix + key + "/" + META for key in TYPES)


def check_link(name, target, files, require, safe_name):
    root = name.split("/")[0]
    if root not in TYPES:
        return False
    if root == visual_plugin.ID and visual_plugin.external(name, target):
        return True
    # Only links inside a registered plugin may ascend, never above the plugin root.
    parts = name.split("/")[:-1]
    for part in target.split("/"):
        if part == "..":
            require(len(parts) > 1, "引用越出插件目录")
            parts.pop()
        else:
            safe_name(part)
            parts.append(part)
    require("/".join(parts) in files, "插件内引用缺少目标 " + target)
    return True


def validate(item, require):
    key = item["id"]
    require(key in TYPES and item.get("profile") == "plugin"
            and item.get("buildRules") == "1.2.0", "只允许已审核插件")
    spec = TYPES[key]
    entry = f"plugins/{key}/{META}"
    require(item["entry"] == entry and item["documentation"] == "INSTALL.md"
            and item["version"] == spec.VERSION and item["riskLevel"] == "medium",
            "插件清单、版本或风险不符")
    require(set(item["conflicts"]) == {key, spec.SKILL}, "缺少同名插件或技能冲突提示")
    require(item["licenseFiles"] == spec.LICENSES and item["sharedDependencies"] == spec.SHARED,
            "许可或共享资料缺失")
    require(set(item["inputs"]) == {entry, *spec.SOURCES}, "插件文件与登记范围不符")
    require(isinstance(item["templates"], dict) and set(item["templates"]) == set(spec.GUIDES),
            "插件试用说明不完整")


def assemble(item, source, require, text_ok, template):
    key = item["id"]
    spec = TYPES[key]
    manifest = source[item["entry"]]
    info = json.loads(text_ok(manifest))
    require(info["name"] == key and info["version"] == spec.VERSION and info["skills"] == "./skills/"
            and info["interface"]["defaultPrompt"], "插件清单与来源不符")
    payload = {META: manifest}
    payload.update({target: source[path] for path, target in spec.SOURCES.items()})
    skill = "skills/" + spec.SKILL + "/"
    ui = text_ok(payload[skill + "agents/openai.yaml"])
    require(text_ok(payload[skill + "SKILL.md"]).startswith("---\nname: " + spec.SKILL + "\n")
            and re.findall(r"(?m)^\s*allow_implicit_invocation:\s*(\w+)", ui) == ["false"]
            and spec.PROMPT in ui, "技能名称或手动调用策略不符")
    spec.check(payload, info, require)
    files = {key + "/" + path: data for path, data in payload.items()}
    for name, target in spec.GUIDES.items():
        files[target] = template(name, item["templates"][name])
    start = (f"只在独立测试环境试用完整的 `{key}/` 目录。请先核对同名入口。\n\n"
             "[安装与移除](INSTALL.md) · [依赖与冲突](DEPENDENCIES.md) · [练习](EXAMPLES.md)")
    return key + "/" + META, files, start
