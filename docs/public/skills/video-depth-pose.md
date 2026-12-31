# 视频深度图与骨架转换

[技能目录](../CATALOG.md) · [源码目录](../../../AI_Skills/video-depth-pose/) · [入口文件](../../../AI_Skills/video-depth-pose/SKILL.md) · [使用条件](../THIRD_PARTY.md)

从短片提取相对深度与二维关节。准备一段经授权、主体清楚的测试视频，先检查遮挡最明显的几秒。相对深度不能直接用作真实距离。

## 独立候选用法

从[下载页](../DOWNLOAD.md)构建 v0.1.0 r1。解压后进入内层 `video-depth-pose/`。使用已有的 Python 3.10+ 环境。先替换两个示例模型路径，不提供权重时不能推理。

```sh
python -IB scripts/check_environment.py --depth-model "./models/depth" --pose-model "./models/pose.pt"
python -IB scripts/run_conversion.py sample.mp4 --depth-model "./models/depth" --pose-model "./models/pose.pt" --output-dir trial-01 --max-seconds 3
```

两个转换入口均要求显式指定模型。默认临时缓存，可用 `--cache-dir` 指向独立目录。需要保留声音时预检与运行均传入 `--keep-audio`。预检不会加载权重。结果只交付到新建或空目录，失败时另选目录，不重用部分输出。独立包不含源码版的工作站启动器。

## 以下为原仓库源码用法

源码版本具有独立的默认路径逻辑，转换会清理部分同名输出。请使用新的空目录。

- 使用独立 Python 环境并核对[依赖清单](../../../AI_Skills/video-depth-pose/scripts/requirements.txt)。模型权重未随仓库提供。
- 默认模型为 `Depth-Anything-V2-Small-hf` 与 `yolo11n-pose.pt`。核对模型来源、使用条件和本地路径。转换脚本支持 `--depth-model` 和 `--pose-model` 指定本地文件夹与权重。
- 需要保留源音频时才加 `--keep-audio`，并先检查 FFmpeg。默认试样可用无声素材。

## 先检查再处理

在技能目录执行[环境检查](../../../AI_Skills/video-depth-pose/scripts/check_environment.py)。它按默认位置查找模型。

```sh
python scripts/check_environment.py
```

查看 `missing_python_packages`、`missing_local_weights`、`gpu` 与 `ready`。缺依赖时先补齐并复查。若自备了其他路径的权重，默认位置的检查结果不会验证这些文件。以下[转换示例](../../../AI_Skills/video-depth-pose/scripts/convert_video.py)假定默认位置已就绪，当前目录有 `sample.mp4`，输出使用新的空目录。

```sh
python scripts/convert_video.py sample.mp4 --output-dir trial-01 --max-seconds 3
```

该命令没有启用模型下载。检查 `depth.mp4`、`pose.mp4`、`depth_pose.mp4`、`comparison.mp4` 与 `validation_report.json`，核对时长、人物切换和手脚关节。若人物重叠时跟踪发生跳变，应保留失败时间点，暂缓整段处理。

也可显式请求 `$video-depth-pose 先列出处理这段短片所缺的依赖，暂不转换。`
