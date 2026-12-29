# Windows 渲染操作
交互面板位于渲染属性 → Even | 商业渲染。确认操作符注册后可调用 bpy.ops.even.render_engine(mode='preview')，也可选 product 或 final。面板保留画幅、输出尺寸与格式。普通桥接预览不作为引擎或终稿证明。

批处理使用已保存副本。从工作台 Git 根目录运行 PowerShell 示例（按提示输入副本路径）：

```powershell
$runner = Join-Path (git rev-parse --show-toplevel) 'tools\blender\EvenStudio.cmd'
$inputBlend = Read-Host '请输入已保存的 .blend 副本完整路径'
if (!(Test-Path -LiteralPath $runner) -or !(Test-Path -LiteralPath $inputBlend)) { throw 'Check paths' }
& $runner product $inputBlend
```

| 参数 | 引擎 | 长边 | 采样上限 |
|---|---|---:|---:|
| preview / compose / compare | EEVEE | 1280 | 32 |
| product / review | Cycles OptiX | 2048 | 128 |
| final / exr | Cycles OptiX | 4096 | 512 |

省略项目路径需先生成测试罐，见仓库 docs/SKILL_QUICK_REFERENCE_ZH.md。批处理按比例调整长边。指定其他尺寸时另用副本设置实际像素和 100% 缩放，不能直接套固定长边。未找到入口先核对本机工作台。
核验 ENGINE、Cycles 的 DEVICES、OUTPUT、文件可读性及尺寸。Preview 或 Render 在启动器旁。噪点优先检查灯面、反弹和局部采样，比较降噪前后细字。避免无差异重跑整幅 4K。
