#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import argparse
import os
from pathlib import Path
import shutil
import sys


REQUIRED = {
    "cv2": "opencv-python",
    "numpy": "numpy",
    "PIL": "Pillow",
    "torch": "torch",
    "transformers": "transformers",
    "ultralytics": "ultralytics",
    "huggingface_hub": "huggingface-hub",
}


def storage_root(skill_root: Path) -> Path:
    """Local resource layout v2.1. Also works before the terminal reloads its environment."""
    configured = os.environ.get("CODEX_DESIGN_LOCAL")
    if configured:
        root = Path(configured).expanduser()
        if not root.is_absolute():
            raise ValueError("CODEX_DESIGN_LOCAL must be an absolute path")
        return root
    if skill_root.parent.name == "AI_Skills":
        return skill_root.resolve().parents[2] / "Codex_Design_Local"
    return Path.home() / "Codex_Design_Local"


def model_folder(skill_root: Path) -> Path:
    root = storage_root(skill_root)
    local = root / "模型" / "video-depth-pose"
    previous = root / "models" / "video-depth-pose"
    if not local.exists() and previous.is_dir():
        return previous
    legacy = skill_root / "assets" / "models"
    return legacy if not local.exists() and legacy.is_dir() else local


def missing_weights(folder: Path) -> list[str]:
    depth = folder / "depth-anything-v2-small"

    def available(path):
        return path.is_file() and path.stat().st_size > 0

    missing = [file.name for file in (depth / "config.json", depth / "preprocessor_config.json",
                                     folder / "yolo11n-pose.pt") if not available(file)]
    if not any(available(depth / name) for name in ("model.safetensors", "pytorch_model.bin")):
        missing.append("model.safetensors or pytorch_model.bin")
    return missing


def gpu_info():
    import torch

    info = {"cuda_version": torch.version.cuda, "cuda_available": torch.cuda.is_available()}
    if info["cuda_available"]:
        free, total = torch.cuda.mem_get_info()
        info.update(name=torch.cuda.get_device_name(), free_mib=free // 2**20, total_mib=total // 2**20)
    return info


def inspect_environment(folder: Path, keep_audio=False):
    missing = [package for module, package in REQUIRED.items() if importlib.util.find_spec(module) is None]
    weights = missing_weights(folder)
    ffmpeg = bool(shutil.which("ffmpeg"))
    gpu = None
    if "torch" not in missing:
        try:
            gpu = gpu_info()
        except Exception as error:
            gpu = {"probe_error": type(error).__name__}
    return {
        "python": sys.version.split()[0],
        "virtual_environment": sys.prefix != sys.base_prefix or bool(os.getenv("CONDA_PREFIX")),
        "ffmpeg": ffmpeg,
        "ffprobe": bool(shutil.which("ffprobe")),
        "missing_python_packages": missing,
        "missing_local_weights": weights,
        "gpu": gpu,
        "ready": not (missing or weights or (keep_audio and not ffmpeg) or (gpu and "probe_error" in gpu)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check default local video conversion prerequisites")
    parser.add_argument("--keep-audio", action="store_true")
    args = parser.parse_args()
    report = inspect_environment(model_folder(Path(__file__).resolve().parents[1]), args.keep_audio)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
