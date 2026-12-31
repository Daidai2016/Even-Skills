"""One invocation owns one scratch directory. Export never replaces existing files."""
import json
import os
from pathlib import Path
import shutil
import tempfile

VIDEOS = ("depth", "pose", "depth_pose", "comparison")
FILES = [name + ".mp4" for name in VIDEOS] + ["preview_contact_sheet.jpg", "validation_report.json"]


def clean_path(path):
    path = path.expanduser().absolute()
    if path.resolve() != path or path.is_symlink():
        raise ValueError("输出或缓存路径存在重定向，另选独立目录")
    return path


def check_output(path):
    path = clean_path(path)
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise ValueError("请指定新目录或独立空目录，不会清理已有结果")
    return path


def configure(cache):
    # This is called only in the dedicated CLI process, before inference imports.
    os.environ.update(HF_HOME=str(cache / "hf"), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false",
                      YOLO_CONFIG_DIR=str(cache / "yolo"), TORCH_HOME=str(cache / "torch"),
                      MPLCONFIGDIR=str(cache / "mpl"), XDG_CACHE_HOME=str(cache / "cache"))


def redacted(report):
    # Never copy source paths, model identifiers or free-form messages.
    def numbers(row):
        return {k: v for k, v in row.items() if type(v) in (int, float, bool)}
    return dict(success=report["success"] is True, metrics=numbers(report["metrics"]),
                settings=numbers(report["settings"]), source=numbers(report["source"]),
                outputs={name: name + ".mp4" for name in VIDEOS},
                preview="preview_contact_sheet.jpg",
                output_checks={name: numbers(report["output_checks"][name]) for name in VIDEOS})


def deliver(stage, target):
    for name in FILES:
        path = stage / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
            raise ValueError("转换产物不完整")
    report = redacted(json.loads((stage / FILES[-1]).read_bytes()))
    if not report["success"] or not all(x.get("readable") for x in report["output_checks"].values()):
        raise ValueError("结果未达到转换质量要求")
    check_output(target)
    target.mkdir(exist_ok=True)
    for name in FILES:
        with (target / name).open("xb") as out:
            if name == FILES[-1]:
                out.write(json.dumps(report, indent=2, allow_nan=False).encode())
            else:
                with (stage / name).open("rb") as src:
                    shutil.copyfileobj(src, out)


def convert(args, worker):
    target = check_output(args.output_dir)
    args.input = args.input.expanduser().resolve(strict=True)
    args.depth_model = args.depth_model.expanduser().resolve(strict=True)
    args.pose_model = args.pose_model.expanduser().resolve(strict=True)
    if not args.input.is_file() or target.is_relative_to(args.depth_model):
        raise ValueError("输入文件或输出位置不符合要求")
    cache = clean_path(args.cache_dir) if args.cache_dir else None
    if cache and (cache.is_relative_to(target) or target.is_relative_to(cache)
                  or cache.is_relative_to(args.depth_model)):
        raise ValueError("缓存、输出及模型目录需独立")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".video-", dir=target.parent) as tmp:
        root = Path(tmp)
        cache = cache or root / "cache"
        cache.mkdir(parents=True, exist_ok=True)
        args.cache_dir = cache
        args.output_dir = root / "stage"
        previous = Path.cwd()
        try:
            os.chdir(root)
            if worker(args):
                raise ValueError("转换未通过，请检查模型、画面与人物可见度")
        finally:
            os.chdir(previous)
        deliver(args.output_dir, target)
