---
name: video-depth-pose
description: 把人物动作视频转换为单目深度、COCO 骨架和合成控制视频。适用于动作参考和关键点提取，不用于普通剪辑或真实三维绑定。
---

# 视频深度与姿态转换

使用本目录的脚本。先确认主角及可见范围，保留输入文件，给每次转换使用独立输出目录。脚本按最大人物选择目标，多人交错时先判断是否需要裁切。

先激活已有独立环境。Windows 拖放优先用 EVEN_VIDEO_VENV 指定的虚拟环境目录，其次使用 CODEX_DESIGN_LOCAL 下已有的 运行/Even-Vision/even_media.py，最后回退到已激活的 venv 或 Conda。缺环境、依赖或默认权重时停止，不自动安装。Even-Vision 会在子进程中选择即梦或 OpenMontage 的 FFmpeg 和 FFprobe，隔离缓存。手动运行该入口时，用其 .venv/Scripts/python.exe -I -B 调用 even_media.py check 或 even_media.py video 输入文件。其他环境在本技能目录用同一个解释器预检和转换。

执行 python scripts/check_environment.py，保留音频加 --keep-audio。ready 只表示包可发现、默认本机权重文件非空且所需工具通过初筛。检查 CUDA 和可用显存，CPU 可用时无需 CUDA。FFmpeg 在保留音频时必需，缺 ffprobe 时另用可用工具复核。预检不保证模型能加载、视频可读或显存足够。

默认权重位于 CODEX_DESIGN_LOCAL 下的 模型/video-depth-pose/，包括 depth-anything-v2-small/ 与 yolo11n-pose.pt。自定义本地权重用 --depth-model 和 --pose-model，另行核对文件。转换默认只用本地权重或已有缓存，只有用户授权联网获取模型且符合平台网络规则时才可加 --allow-model-download。拖放不会传此参数。

执行 python scripts/convert_video.py "输入视频" --output-dir "输出目录"。默认 15 fps，草稿可用 --fps 8 --max-side 720，快速动作可用 --fps 24 --max-side 1280。要求保留音频时加 --keep-audio。保持原始比例、方向和时长。

## 读取结果

核对 depth.mp4（暖色近）、pose.mp4（黑底骨架）、depth_pose.mp4（合成控制）、comparison.mp4（左右对照）、preview_contact_sheet.jpg 和 validation_report.json。检查 success、时长与帧数，抽看快速动作、交叉遮挡和重新入画处。人物切换或明显错位时说明问题，不能仅凭报告通过交付。

- pose_detection_rate 低于 0.70 时先找漏检帧，检查人物占比、遮挡和多人干扰。必要时裁切或小幅调整 --person-conf，比较漏检和误检。
- 已检测到人但关节缺失时才尝试降低 --keypoint-conf；错误连线多时适度提高。关节绘制阈值不能解决人体漏检。
- 每次只改变与故障相关的参数，保留原结果。说明单目相对深度和二维骨架无法完整表达手指、表情、衣物或道具。
