"""The reviewed photo route and the full shared reference tree form one unit."""
ID = "codex-design-visuals"
VERSION = "0.10.0"
SKILL = "photo-story"
PROMPT = "$codex-design-visuals:photo-story"
PREFIX = "AI_Skills/Graphic_Design/"
LICENSES = ["references/routes/photo-story/NOTICE.txt"]
SHARED = ["references/"]
GUIDES = {"plugin-install.md": "INSTALL.md", "visual-plugin-examples.md": "EXAMPLES.md",
          "visual-plugin-dependencies.md": "DEPENDENCIES.md"}
PATHS = (
    "references/Prompt_Framework.md",
    "references/routes/motion/audit.md",
    "references/routes/motion/loop.md",
    "references/routes/motion/motion-hierarchy.md",
    "references/routes/motion/overlay-design.md",
    "references/routes/motion/shader-transitions.md",
    "references/routes/motion/timing.md",
    "references/routes/motion/transition.md",
    "references/routes/photo-story/NOTICE.txt",
    "references/routes/photo-story/painting.md",
    "references/routes/photo-story/paper-relief.md",
    "references/routes/photo-story/printmaking.md",
    "references/routes/photo-story/specialty.md",
    "references/routes/production/after-effects.md",
    "references/routes/production/illustrator.md",
    "references/routes/production/image-generation.md",
    "references/routes/production/photoshop.md",
    "references/routes/style/texture-graphic.md",
    "references/routes/task/diagnosis.md",
    "references/routes/task/material-redraw.md",
    "references/routes/task/motion-poster.md",
    "references/routes/task/optimization.md",
    "references/routes/task/photo-story.md",
    "references/routes/task/poster-design.md",
    "references/shared/audit.md",
    "references/shared/color.md",
    "references/shared/composition.md",
    "references/shared/conflict-resolution.md",
    "references/shared/hierarchy.md",
    "references/shared/parameter-lock.md",
    "references/shared/subject.md",
    "references/shared/texture.md",
    "references/shared/typography.md",
    "skills/photo-story/SKILL.md",
    "skills/photo-story/agents/openai.yaml",
)
SOURCES = {PREFIX + name: name for name in PATHS}


def external(name, target):
    # References only. The builder never resolves URLs.
    return name == ID + "/references/routes/production/image-generation.md" and target in {
        "https://developers.openai.com/api/docs/guides/image-prompting",
        "https://learn.chatgpt.com/docs/image-generation",
    }


def check(payload, info, require):
    require(PROMPT in info["interface"]["defaultPrompt"], "视觉插件调用名不符")
    notice = payload[LICENSES[0]]
    require(b"iotate/photo-story" in notice and "MIT 许可证" in notice.decode("utf-8-sig"),
            "技法来源与原许可不可省略")
