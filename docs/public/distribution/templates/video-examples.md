# 三秒试样

从 `video-depth-pose/` 打开终端。把路径替换为实际文件。准备画面主体清晰、获准处理的短片。

```sh
python -IB scripts/check_environment.py --depth-model "./models/depth" --pose-model "./models/pose.pt"
python -IB scripts/run_conversion.py "sample.mp4" --depth-model "./models/depth" --pose-model "./models/pose.pt" --output-dir "./trial-01" --device cpu --max-seconds 3
```

检查 depth、pose、depth_pose、comparison 四个 MP4 以及 preview_contact_sheet.jpg。报告 validation_report.json 仅输出数值指标、检查结果和相对文件名，不附原始路径。人物检出率至少 70% 只是程序条件，仍要检查手脚、遮挡、多人切换及画面同步。
