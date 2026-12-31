---
name: video-depth-pose
description: 从授权人物短片提取时间对齐的相对深度与二维骨架。仅在用户手动调用并指定本地模型和新输出目录时使用。
---

# 本地视频分析

先确认素材使用权限、输入视频、深度模型目录、姿态权重、新的输出目录及是否保留音频。仅使用用户信任的本地权重，禁止自动下载、安装或覆盖已有结果。说明可能写入的缓存位置。

在此技能目录中使用具备`[依赖](scripts/requirements.txt)`的 Python 3.10 或更高版本。路径示例必须换为用户指定的位置。

```sh
python -IB scripts/check_environment.py --depth-model "./models/depth" --pose-model "./models/pose.pt"
python -IB scripts/run_conversion.py "sample.mp4" --depth-model "./models/depth" --pose-model "./models/pose.pt" --output-dir "trial-01" --max-seconds 3
```

缺依赖或模型时停止并说明缺项。先核对试样，再决定是否另选目录处理全片。查看 validation_report.json、预览及四个视频，核对人物切换、遮挡、画幅和时间对齐。说明失败帧和二维骨架局限。相对深度不代表真实距离。
