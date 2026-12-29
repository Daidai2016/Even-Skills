@echo off
chcp 65001 >nul
setlocal DisableDelayedExpansion

if "%~1"=="" (
  echo 请把 MP4、MOV、MKV 或 WebM 人物动作视频拖到这个文件上。
  pause
  exit /b 1
)

set "SKILL_DIR=%~dp0"
set "INPUT_VIDEO=%~f1"
set "OUTPUT_DIR=%~dpn1_深度骨骼输出"

if not defined EVEN_VIDEO_VENV if defined CODEX_DESIGN_LOCAL if exist "%CODEX_DESIGN_LOCAL%\运行\Even-Vision\even_media.py" goto evenvision

if defined VIRTUAL_ENV set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if defined EVEN_VIDEO_VENV set "PY=%EVEN_VIDEO_VENV%\Scripts\python.exe"
if not defined EVEN_VIDEO_VENV if not defined VIRTUAL_ENV if not defined CONDA_PREFIX (
  echo 请先激活独立环境，或将 EVEN_VIDEO_VENV 设为已有虚拟环境目录。
  pause
  exit /b 1
)
if defined CONDA_PREFIX if not defined VIRTUAL_ENV if not defined EVEN_VIDEO_VENV set "PY=%CONDA_PREFIX%\python.exe"

"%PY%" -B "%SKILL_DIR%scripts\check_environment.py"
if errorlevel 1 (
  echo 环境预检未通过，请核对解释器、依赖和本机权重。未自动安装或下载。
  pause
  exit /b 1
)

echo 开始转换："%INPUT_VIDEO%"
"%PY%" -B "%SKILL_DIR%scripts\convert_video.py" "%INPUT_VIDEO%" --output-dir "%OUTPUT_DIR%"
if errorlevel 1 (
  echo 转换未通过质量验证，请查看输出目录中的 validation_report.json。
  pause
  exit /b 1
)

echo.
echo 转换成功："%OUTPUT_DIR%"
start "" "%OUTPUT_DIR%"
pause
exit /b 0

:evenvision
set "VISION=%CODEX_DESIGN_LOCAL%\运行\Even-Vision"
"%VISION%\.venv\Scripts\python.exe" -X utf8 -I -B "%VISION%\even_media.py" video "%INPUT_VIDEO%"
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo 转换未通过，请核对上方提示。
pause
exit /b %RC%
