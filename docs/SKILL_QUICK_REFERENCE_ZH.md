# 日常 Skill 中文速查表

在 Codex 输入框里键入 `$` 选择技能，或直接复制右栏整句。示例中的“附图”“上文”和“日志”需要换成你的实际材料。每次选一个技能即可。

**快速选择**　想法太模糊用 `$grilling`，已有草稿用 `$sharpen`，想看短答案用 `$caveman`，准备换会话用 `$handoff`。

[需求与提示词](#需求与提示词) · [翻译与沟通](#翻译与沟通) · [生图与平面设计](#生图与平面设计) · [Blender 产品摄影](#blender-产品摄影) · [演示与动态视觉](#演示与动态视觉) · [排错与检查](#排错与检查) · [任务与交接](#任务与交接)

## 需求与提示词

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 优化提示词 | `$sharpen` | `$sharpen 把“做一张高级感的茶饮海报”改成可复制的提示词，写清构图、光线、留白和验收标准。先不生图。` |
| 让助手主动追问 | `$grilling` | `$grilling 我要给新茶做上市主视觉。先问最影响设计的两个问题，每题给建议，等我回答再继续。` |
| 理解模糊反馈 | `$reframe` | `$reframe 客户说“这张海报不够高级”。结合附图，列出三种可能的意思、判断依据和我该追问的话。` |
| 动手前确认理解 | `$in-your-own-words` | `$in-your-own-words 复述刚才的改稿要求，分清必须改、必须保留和还没确定的内容。先别改图。` |

## 翻译与沟通

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 中英互译 | `$translator` | `$translator 把“春山入盏，清香自来”译成英文，给直译、意译和适合包装的短句各一版。` |
| 让文案更自然 | `$humanizer` | `$humanizer 把上面的提案改成我向客户当面介绍的语气。保留数字和承诺，删掉空话。` |
| 看懂技术进度 | `$bro` | `$bro 用三句话解释上一条部署日志。做完了什么、哪里卡住了、会不会影响今天使用？` |
| 只看结论 | `$caveman` | `$caveman 本次回答限三条，先给结论，再列风险和下一步。保留报错原文和版本号。` |

## 生图与平面设计

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 从参考图反推提示词 | `$image-prompt-reverse` | `$image-prompt-reverse 分析附图的主体占比、光线、材质和留白，写一条中文生图提示词。保留构图，把主体换成一罐茶。` |
| 没有参考图，先选风格 | `$gpt-image-2-style-library` | `$gpt-image-2-style-library 为春茶包装从风格库选两个差异明显的方向，各写一条竖版 4:5 提示词。先不生图。` |
| 设计或重做 App 图标 | `$app-logo-design` | `$app-logo-design 为散步记录应用“慢行”设计图标。希望让人想到轻松探索，避免像运动打卡。先确认第一印象，再给我看风格参考。这轮只做概念，定稿后再准备 iOS 和 Android 资源。` |
| 设计中文标题字 | `$chinese-lettering` | `$chinese-lettering 为“春山入盏”设计两款标题字，一款细劲、一款厚重。只给提示词，画面只出现这四个字。` |
| 花卉转肌理插画 | `$floral-texture-poster` | `$floral-texture-poster 根据附图写丝印纸纹转绘提示词。保留花朵数量、朝向和原配色，简化叶脉，背景留白。` |

## Blender 产品摄影

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 酒瓶包装与商业渲染 | `$even-blender` | `$even-blender 以已保存的酒瓶副本为准，锁定瓶型、中文和相机，只比较砖红与深红两版瓶贴，用 EEVEE 出同机位预览。` |

[工作台使用说明与 12 个示例](AI视觉设计工作台使用说明.html#s7) · [13 篇指南索引](../AI_Skills/even-blender/SKILL.md) · [批处理参数](../AI_Skills/even-blender/references/rendering.md)

**从哪一步开始**　在 Codex 输入 $even-blender，写明底稿、锁定项、允许改动和交付规格。操作前核对场景与未保存修改。后台只能读取磁盘副本。

**按任务选读，控制 Token**　主入口索引 13 篇指南。简单任务直接处理，复杂任务按阶段选读。长日志、反复看图和重试都会增加上下文用量。采样主要影响 GPU 时间，不能据此推算 Token。

**参考图与局部改稿**　区分结构、配色和版式参照。全图还原先对齐轮廓与透视，再看光影、材质和文字，最多三轮，达标就停。编辑共享材质前先隔离副本。

**EEVEE 快速比较**　批处理 preview、compose、compare 按比例输出长边 1280 px，目标 32 采样。每次输出一张，比较多版要分别出图。相机、曝光和灯光保持一致。

**Cycles 材质与终稿**　product 或 review 用 OptiX GPU，长边 2048 px、最多 128 采样。final 用长边 4096 px、最多 512 采样。无法使用 OptiX 时停止并检查设备。面板只切换预设，保留原尺寸和格式。

**素材、校对与 Adobe 交接**　从面板打开素材站，下载前逐项核对商用和再分发许可。交付前按原尺寸检查中文、透视和边缘。final 输出 16 位 PNG，exr 输出含物体和材质 Cryptomatte 的多层 EXR，接收端需支持相应通道。

### 新电脑安装与复现

1. 使用 Windows、Blender 5.3 和 NVIDIA OptiX 设备。脚本按 Blender 默认安装路径编写。在工作台根目录运行 `tools\blender\InstallEvenBlender.cmd`，重启 Codex 和 Blender。在渲染属性中检查「Even | 商业渲染」。此项是单独安装的用户技能，不随受管清单同步。安装器保留已有文件，冲突时先备份并移走旧技能目录和旧面板文件再安装。
2. 桌面「Skill 中文速查表」刷新时读取当前用户的 `.agents\skills\even-blender\SKILL.md` 文件头。查不到时先核对安装位置。在仓库根目录用 PowerShell 执行下列命令，路径换成已保存的副本。输出在启动器旁的 Preview 或 Render。核对日志 ENGINE、DEVICES（Cycles）与 OUTPUT，再打开成图检查尺寸。
3. 可选测试罐仅在首次运行下面最后一行时生成，之后可省略项目路径。程序若发现同名测试文件会停止。素材、登录状态和本机偏好均不随仓库分发。已安装并启用 BlenderKit 时，可通过 BlendkitLogin.cmd 发起登录，使用系统代理，优先 Chrome。连接失败先检查插件联网权限与代理。

```powershell
.\tools\blender\EvenStudio.cmd preview 'D:\Project\Bottle-v03.blend'
.\tools\blender\EvenStudio.cmd product 'D:\Project\Bottle-v03.blend'
& "$env:ProgramFiles\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --disable-autoexec --python-exit-code 1 -P .\tools\blender\setup.py
```

## 演示与动态视觉

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 规划可编辑演示稿 | `$ppt-master` | `$ppt-master 把上面的品牌提案规划成 6 页 16:9 演示稿。先列每页主张、配图和可编辑元素，等我确认再制作。` |
| 把步骤画成图 | `$diagram-design` | `$diagram-design 将“需求确认、出样、客户审核、返修、定稿”画成流程图，标明退回路径，交付独立 HTML 文件。` |
| 写短视频分镜 | `$openmontage` | `$openmontage 用现有产品照片规划 15 秒竖屏短片。按时间列出画面、字幕和转场，只给分镜，不上传素材。` |
| 设计循环动效 | `$floral-texture-motion-poster` | `$floral-texture-motion-poster 基于已确认的花卉母版，设计 6 秒无缝循环。标题固定，花瓣轻摆，列出分层要求和首尾衔接方法。` |

## 排错与检查

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 定位故障 | `$systematic-debugging` | `$systematic-debugging 根据上面的同步日志，找到最早失败的步骤。区分已知事实和推测，先做只读检查。` |
| 防止重复出错 | `$correct` | `$correct 对比这两次导出错尺寸的记录，找共同原因，建议一个能在导出前拦住错误的检查。先不改脚本。` |
| 审查未提交改动 | `$code-review` | `$code-review 审查当前 Git 差异，只列会导致功能回退的问题。给出文件位置、触发条件和验证方法。` |
| 精简项目规则 | `$no-prose` | `$no-prose 只读检查 AGENTS.md，列出能由现有脚本自动验证的规则，指出哪些仍需要人工判断。` |

## 任务与交接

| 想做什么 | 手动命令 | 复制到 Codex |
| --- | --- | --- |
| 整理技术规格 | `$to-spec` | `$to-spec 把刚才确认的批量导出需求整理成规格，写清输入、命名、冲突处理和验收条件。未决事项单列。` |
| 把规格拆成任务 | `$to-tickets` | `$to-tickets 把上面的规格拆成可独立验收的任务。每项列依赖、改动范围和通过标准，只在聊天里输出。` |
| 换新会话继续 | `$handoff` | `$handoff 为下一次会话整理交接文档，写明已确认参数、文件路径、验证结果和下一步。附一句接手提示。` |
| 复盘返工 | `$retro` | `$retro 复盘本次改稿，依据现有记录找出最耗时的两次返工，各给一条下次开工前就能做的检查。记录不足请注明。` |

## 少写提示词的三种用法

- **接着上文改**　`$sharpen 沿用上面的尺寸和配色，只补光线与材质描述。`
- **限定输出**　`$caveman 只列改动点，最多 5 条，不重复背景。`
- **分两轮做**　先发 `$grilling 帮我确定包装设计方向，每轮只问一个问题。` 确认后再发 `$sharpen 把刚才定下的方向写成一条生图提示词。`
