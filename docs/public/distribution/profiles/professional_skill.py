"""The complete Blender reference set and the original license stay together."""
TEMPLATES = {"blender-dependencies.md": "DEPENDENCIES.md", "blender-examples.md": "EXAMPLES.md"}
NOTE = ("只评审方案时无需启动 Blender。执行真实操作需要独立运行环境。"
        "参考资料中的工作站启动器不随包分发，请跳过专用命令。"
        "安装时保留[许可文件](even-blender/LICENSE.txt)。")
TOPICS = (
    "camera-cinematography", "compositing", "geometry-nodes", "hard-surface", "lighting",
    "lookdev", "materials", "procedural-modeling", "qa-review", "reference-match",
    "rendering", "scene-assembly", "uv-workflow",
)


def validate(item, extras, require):
    require(item["id"] == "even-blender" and item["licenseFiles"] == ["LICENSE.txt"],
            "专业技能必须保留许可")
    require(extras == {"LICENSE.txt"} | {f"references/{topic}.md" for topic in TOPICS},
            "Blender 许可或专题清单不符")


def check(files, require):
    license_text = files["even-blender/LICENSE.txt"].decode("utf-8-sig")
    require("MIT License" in license_text and "blender-skills contributors" in license_text,
            "需核对 Blender 许可及署名")
