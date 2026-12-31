"""Export the original validator with Windows line endings and isolated examples."""
TEMPLATES = {
    "workflow-dependencies.md": "DEPENDENCIES.md",
    "workflow-examples.md": "EXAMPLES.md",
    "experiment.md": "example-project/experiments/example.md",
    "prompt.md": "example-project/prompts/example.md",
    "workflow.md": "example-project/workflows/example.md",
}
NOTE = ("只需评审时直接提供实验记录。要测试脚本，请使用外层 example-project 中的练习副本，"
        "先阅读 DEPENDENCIES.md。结构校验无法替代人工评审。本包不安装插件。")
SCRIPT = "scripts/validate-promotion.ps1"


def validate(item, extras, require):
    require(item["id"] == "promote-creative-workflow" and not item["licenseFiles"],
            "工作流配置不符")
    require(extras == {SCRIPT, "references/AIGC_CREATIVE_RULES.md",
                       "references/creative_capability_promotion.md", "references/quality-gates.md"},
            "工作流只允许指定脚本与三份参考资料")


def check(files, require):
    script = "promote-creative-workflow/" + SCRIPT
    data = files[script]
    require(data.startswith(b"\xef\xbb\xbf") and b"\r" not in data, "校验脚本须为带 BOM 的规范源文件")
    files[script] = data.replace(b"\n", b"\r\n")
