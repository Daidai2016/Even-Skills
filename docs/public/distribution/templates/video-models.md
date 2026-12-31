# 模型准备

仅使用来源可信且已获授权的本地模型。包内不含模型或下载工具。深度模型参考 Depth Anything V2 Small HF 的本地目录结构，包含 config.json、preprocessor_config.json 和 model.safetensors 或 pytorch_model.bin。姿态模型使用兼容 COCO-17 的本地 YOLO 姿态 .pt 文件。

使用 `--depth-model` 和 `--pose-model` 明确指定位置。预检只核对配置可读、文件非空及依赖版本，无法保证权重可信或推理兼容。使用前按提供者记录核实来源、许可与摘要。
