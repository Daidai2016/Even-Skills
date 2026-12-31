"""Reuse the original workflow files, matching the Windows plugin script format."""
from . import workflow_skill

ID = "codex-design-workflows"
VERSION = "0.1.5"
SKILL = "promote-creative-workflow"
PROMPT = "$promote-creative-workflow"
LICENSES = []
SHARED = []
GUIDES = {"plugin-install.md": "INSTALL.md", "workflow-plugin-examples.md": "EXAMPLES.md",
          "workflow-plugin-dependencies.md": "DEPENDENCIES.md"}
SOURCES = {
    "AI_Skills/" + SKILL + "/" + path: "skills/" + SKILL + "/" + path
    for path in ("SKILL.md", "agents/openai.yaml", workflow_skill.SCRIPT,
                 "references/AIGC_CREATIVE_RULES.md", "references/creative_capability_promotion.md",
                 "references/quality-gates.md")
}


def check(payload, info, require):
    name = SKILL + "/" + workflow_skill.SCRIPT
    scripts = {name: payload["skills/" + name]}
    workflow_skill.check(scripts, require)
    payload["skills/" + name] = scripts[name]
