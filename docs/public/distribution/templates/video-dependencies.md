# 环境

准备独立 Python 3.10+ 环境，依赖及最低版本见 `[requirements.txt](video-depth-pose/scripts/requirements.txt)`。使用者自行核对依赖及驱动兼容性。预检读取已安装发行包元数据。GPU 可用性留到正式调用时检查，可加 `--device cpu`。

只有 `--keep-audio` 需要本地 FFmpeg，预检和实际运行要同时指定此参数。默认静音。缓存默认随本次临时目录清理，可指定独立的 `--cache-dir`。建议使用隔离的离线环境。程序限制 Python 网络调用并关闭自动安装，不能替代系统隔离。
