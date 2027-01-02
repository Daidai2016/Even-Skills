"""Local allowlist. No module names or output paths are loaded from JSON."""
from . import standard_skill, professional_skill, workflow_skill, plugin, video_tool
from .plugin import is_manifest, check_link

SPECIAL = {"professional-skill": professional_skill, "workflow-skill": workflow_skill}
DEFAULT = "standard-skill"


def validate(item, require):
    if item["id"] == video_tool.ID and item.get("profile") == "video-tool":
        return video_tool.validate(item, require)
    if item["type"] == "plugin":
        return plugin.validate(item, require)
    require(item["id"] not in plugin.TYPES and ("buildRules" not in item or (item.get("buildRules") in ("1.4.0", "1.9.0")
            and item.get("profile") == DEFAULT)), "不能变更组件类型")
    extras = standard_skill.validate(item, require)
    profile = item.get("profile", DEFAULT)
    if profile == DEFAULT:
        require((item.get("packageFormat") == 3 or not item.get("licenseFiles")) and not item.get("templates"), "普通技能不支持扩展文件")
        standard_skill.standard(item, extras, require)
        return
    require(profile in SPECIAL and item.get("packageFormat") == 2, "不支持的专业技能类型或格式")
    module = SPECIAL[profile]
    module.validate(item, extras, require)
    require(isinstance(item["templates"], dict) and item["templates"].keys() == module.TEMPLATES.keys(),
            "离线说明或示例不完整")


def assemble(item, source, require, text_ok, offline, template):
    if item["type"] == "plugin":
        return plugin.assemble(item, source, require, text_ok, template)
    if item.get("profile") == "video-tool":
        return video_tool.assemble(item, source, require, text_ok, template)
    entry, files, start = standard_skill.assemble(item, source, require, text_ok)
    module = SPECIAL.get(item.get("profile"))
    if module:
        module.check(files, require)
        for name, target in module.TEMPLATES.items():
            files[target] = template(name, item["templates"][name])
        start += "\n\n[依赖与使用边界](DEPENDENCIES.md) · [独立练习](EXAMPLES.md)"
        start += "\n\n" + module.NOTE
    return entry, files, start
