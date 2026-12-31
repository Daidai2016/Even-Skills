"""Generate a portable CLI from exact reviewed source sections. Never run inference at build time."""
import hashlib

ID = "video-depth-pose"
ROOT = "AI_Skills/" + ID + "/"
CORE = ROOT + "scripts/convert_video.py"
ADAPTER = "adapters/video_depth_pose/"
DIGEST = "f123dee8771422781b599685e9b7d2e3331a381dbe3b1202ebe413f0d3e76839"
GUIDES = {"video-skill.md": ID + "/SKILL.md", "video-install.md": "INSTALL.md",
          "video-models.md": "MODELS.md", "video-dependencies.md": "DEPENDENCIES.md",
          "video-examples.md": "EXAMPLES.md", "video-troubleshooting.md": "TROUBLESHOOTING.md"}
for filename in ("check_environment.py", "run_conversion.py", "runtime_paths.py"):
    GUIDES[ADAPTER + filename] = ID + "/scripts/" + filename


def validate(item, require):
    require(item["id"] == ID and item["type"] == "skill" and item["profile"] == "video-tool"
            and item.get("buildRules") == "1.3.0" and item["entry"] == CORE
            and item["documentation"] == "INSTALL.md" and item["riskLevel"] == "high"
            and not item["licenseFiles"], "视频适配条目不符")
    require(set(item["inputs"]) == {CORE, ROOT + "agents/openai.yaml", ROOT + "scripts/requirements.txt"}
            and item["inputs"][CORE] == DIGEST and set(item["templates"]) == set(GUIDES),
            "只允许已审核的转换核心、依赖、界面、适配脚本和说明")


def adapt(raw, require):
    require(hashlib.sha256(raw).hexdigest() == DIGEST, "视频核心变化，请重新审查适配规则")
    text = raw.decode("utf8")

    def section(start, end, replacement):
        nonlocal text
        require(text.count(start) == text.count(end) == 1 and text.index(start) < text.index(end),
                "核心结构变化，停止适配")
        text = text[:text.index(start)] + replacement + text[text.index(end):]

    section("from check_environment import", "import cv2", """if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from run_conversion import main
    sys.exit(main())

""")
    section("DEFAULT_DEPTH_MODEL =", "COCO_NAMES =", "")
    section("def parse_args()", "def choose_device", "")
    section("def load_depth_model(", "@dataclass\nclass DepthNormalizer", """def load_depth_model(source, cache, device):
    options = dict(cache_dir=str(cache), local_files_only=True)
    processor = AutoImageProcessor.from_pretrained(str(source), **options)
    model = AutoModelForDepthEstimation.from_pretrained(str(source), **options)
    model.eval().to(device)
    return processor, model

""")
    section("def main() -> int:", "    started = time.perf_counter()", """def process(args):
    input_path = args.input
    output_dir = args.output_dir
    output_dir.mkdir(exist_ok=False)

""")
    section("    skill_root = ", "    device = choose_device", "")
    section('    print(f"Loading depth model:', "    temp_paths = {", """    depth_processor, depth_model = load_depth_model(args.depth_model, args.cache_dir, device)
    pose_model = YOLO(str(args.pose_model))

""")
    section("    for path in [*temp_paths.values()", "    writers = {", "")
    section('        "models": {', '        "metrics": {', "")
    text = text[:text.index('    print(json.dumps(report,')] + "    return 0 if success else 2\n"
    text = text.replace('not getattr(torch.backends, "mps", None)',
                        'not (getattr(torch.backends, "mps", None) and torch.backends.mps.is_available())')
    text = text.replace('ffmpeg = shutil.which("ffmpeg")', 'ffmpeg = shutil.which("ffmpeg") if keep_audio else None')
    text = text.replace('ffmpeg, "-y"', 'ffmpeg, "-n"')
    for word in ("allow_download", "skill_root", "storage_root", "resolved_depth_model",
                 "resolved_pose_model", "path.unlink(", "model_folder", "os.chdir("):
        require(word not in text, "转换核心有未适配的依赖")
    compile(text, "convert_video.py", "exec")
    return text.encode()


def assemble(item, source, require, text_ok, template):
    validate(item, require)
    files = {dest: template(name, item["templates"][name]) for name, dest in GUIDES.items()}
    files[ID + "/scripts/convert_video.py"] = adapt(source[CORE], require)
    for rel in ("agents/openai.yaml", "scripts/requirements.txt"):
        files[ID + "/" + rel] = source[ROOT + rel]
    ui = text_ok(files[ID + "/agents/openai.yaml"])
    require("allow_implicit_invocation: false" in ui and "$" + ID in ui, "视频入口须为手动调用")
    for name, content in files.items():
        if name.endswith(".py"):
            compile(content, name, "exec")
    start = ("按[安装说明](INSTALL.md)选择技能或命令行模式，准备[本地模型](MODELS.md)和"
             "[运行环境](DEPENDENCIES.md)。先做[三秒练习](EXAMPLES.md)，失败时查看"
             "[故障排查](TROUBLESHOOTING.md)。请使用独立空目录。")
    return ID + "/SKILL.md", files, start
