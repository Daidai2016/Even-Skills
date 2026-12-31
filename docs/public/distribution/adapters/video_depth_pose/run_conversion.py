"""Both public conversion entry points run these checks before heavy imports."""
import argparse
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_environment
import runtime_paths


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
        raise OSError("独立转换仅允许本地输入")


def worker(args):
    runtime_paths.configure(args.cache_dir)
    sys.addaudithook(offline)
    import convert_video
    return convert_video.process(args)


def main():
    parser = argparse.ArgumentParser(description="独立视频转换，仅使用自备本地模型")
    check_environment.arguments(parser)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--max-seconds", type=float)
    parser.add_argument("--fps", type=float, default=15.0)
    parser.add_argument("--max-side", type=int, default=1280)
    parser.add_argument("--pose-imgsz", type=int, default=640)
    parser.add_argument("--person-conf", type=float, default=0.25)
    parser.add_argument("--keypoint-conf", type=float, default=0.30)
    args = parser.parse_args()
    if not all(math.isfinite(x) and x > 0 for x in (args.fps, args.max_side, args.pose_imgsz)
               + (() if args.max_seconds is None else (args.max_seconds,))):
        parser.error("帧率、时长与尺寸必须为正数")
    if not all(0 <= v <= 1 for v in (args.person_conf, args.keypoint_conf)):
        parser.error("置信度应在 0 到 1 之间")
    try:
        runtime_paths.check_output(args.output_dir)
        report = check_environment.inspect_environment(args)
        if not report["ready"]:
            print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
            return 1
        runtime_paths.convert(args, worker)
        print("转换完成，请核对输出及脱敏报告")
        return 0
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print("转换未完成", type(exc).__name__, str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
