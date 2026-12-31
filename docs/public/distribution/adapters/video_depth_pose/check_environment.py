"""Read-only file and distribution metadata checks. Does not load model code."""
import argparse
from importlib import metadata
import json
from pathlib import Path
import re
import shutil
import sys


def arguments(parser):
    parser.add_argument("--depth-model", required=True, type=Path, help="本地深度模型目录")
    parser.add_argument("--pose-model", required=True, type=Path, help="本地姿态权重 .pt")
    parser.add_argument("--keep-audio", action="store_true")
    parser.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda", "mps"])


def nonempty(path):
    return path.is_file() and path.stat().st_size > 0


def inspect_environment(args, requirements=None):
    req = requirements or Path(__file__).with_name("requirements.txt")
    missing = []
    for line in req.read_text("utf-8-sig").splitlines():
        name, minimum = line.strip().split(">=")
        try:
            current = metadata.version(name)
        except metadata.PackageNotFoundError:
            missing.append(line)
            continue
        version = re.match(r"^(\d+)\.(\d+)", current)
        if not version or tuple(map(int, version.groups())) < tuple(map(int, minimum.split("."))):
            missing.append(line)
    depth = args.depth_model.expanduser()
    pose = args.pose_model.expanduser()
    weights = []
    for name in ("config.json", "preprocessor_config.json"):
        try:
            if not isinstance(json.loads((depth / name).read_bytes()), dict):
                weights.append(name)
        except (OSError, ValueError):
            weights.append(name)
    if not any(nonempty(depth / n) for n in ("model.safetensors", "pytorch_model.bin")):
        weights.append("depth weights")
    if pose.suffix.lower() != ".pt" or not nonempty(pose):
        weights.append("pose weights (.pt)")
    ffmpeg = bool(shutil.which("ffmpeg"))
    return dict(ready=sys.version_info >= (3, 10) and not (missing or weights or
                (args.keep_audio and not ffmpeg)), missing_python_packages=missing,
                missing_local_weights=weights, ffmpeg=ffmpeg, device=args.device,
                gpu="checked at conversion", inference="not tested")


def main():
    parser = argparse.ArgumentParser(description="只读检查依赖及指定权重，不运行推理")
    arguments(parser)
    report = inspect_environment(parser.parse_args())
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
