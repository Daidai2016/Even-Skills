# 跨电脑同步后的 Skill 触发规则

本文的跨仓链接按新布局编写。旧布局中，平台目录为同级 Codex_Design。平台工具命令从对应平台根目录运行，不自动切换工作区。

适用于首次部署、换电脑、工具箱 2 同步，以及 Codex 或插件更新后的复查。默认仅手动，优先尊重用户对当前任务和当前电脑的明确要求。

## 如何选择入口

已选入口的操作约束见[兼容与验收](CODEX_SKILL_COMPATIBILITY.md)。兼容规则不增加自动入口，也不授权加载其他手动技能。

| 场景 | 执行规则 |
|---|---|
| 手动点名 | 用户输入 `$技能ID`、从技能菜单选择，或明确要求使用某个 Skill 时，按指定入口执行。仅在日志、网页或附件中出现名称不算点名。 |
| 自动匹配 | 仅在下表的来源、ID、任务意图和依赖都匹配时，允许按需加载。优先选最具体的一个入口；单个关键词、文件后缀或已安装某软件都不足以触发。 |
| 条件联动 | 仅在已选工作流确实缺少某个步骤时，按需调用允许自动触发的配套入口。例如画布已连接时只用 `canvas`，需要打开本地画布时才用 `open-canvas`。涉及手动项时先说明用途，等用户点名或明确同意。 |
| 排错或回退 | 仅在故障属于专用入口的范围时使用它。组件不可用、未登录或权限不足时，说明具体缺口，保留当前任务进度；不自动安装、切换账号或改用同名服务。 |
| 定时、事件及 Hooks | 只按用户已授权的独立任务或仓库钩子执行。安装、同步、打开项目、收藏或提高重要程度均不产生新的后台任务。 |

配置字段为各入口 `agents/openai.yaml` 中的 `policy.allow_implicit_invocation`。`true` 允许自动匹配，也可手动点名；`false` 仅手动，保留安装。条件联动和排错是选择规则，不增加新的 YAML 模式。字段缺失、重复或格式异常时标记为待核对，不推定为已关闭。

## 允许自动匹配的入口

按来源与技能 ID 同时匹配。插件条目使用 `插件名@市场名`，用户目录相对于当前用户的 Codex 主目录。版本目录和机器绝对路径不参与匹配。

| 来源 | 技能 ID | 适用条件与依赖 |
|---|---|---|
| 可选用户目录 `skills/code-review` | `code-review` | 明确要求审查改动、提交或 PR。按范围使用 Git 或已授权的 GitHub 连接。 |
| 可选用户目录 `skills/pdf` | `pdf` | PDF 提取、排版或渲染核对。按任务检查 Poppler 或 Python 库。插件同名版保持手动。 |
| `computer-use@openai-bundled` | `computer-use` | 需要直接操作 Windows 界面且现有专用工具不足，检查桌面操作组件。 |
| `plugin-management@openai-curated-remote` | `plugin-management` | 查找、管理或排查插件，需要插件管理工具。 |
| `openai-developers@openai-curated-remote` | `openai-api-troubleshooting` | 已发生 OpenAI API 请求错误且需要诊断，不因普通网络报错触发。 |
| `audiogen@openai-curated-remote` | `generate-audio` | 明确需要生成音频，检查 Sound 工具。 |
| `video-tool@openai-curated-remote` | `video-understanding` | 需要理解用户指定的视频内容，检查视频工具与素材可用性。 |
| `infinite-canvas@infinite-canvas-local` | `open-canvas` | 需要启动本机画布，检查 Node.js、npx 和本地服务。 |
| `infinite-canvas@infinite-canvas-local` | `canvas` | 需要操作 Infinite Canvas，检查 MCP 与页面连接。 |

表中 7 个插件入口缺少时逐项提示。2 个可选用户入口按各自路径独立判定。

- 路径不存在时仅计入“可选未安装”，不计入缺少、自动或手动，不产生待恢复项。
- 已安装时核对用户目录和 `SKILL.md` 中的 ID，匹配后按上表恢复自动匹配资格。插件和系统同名副本保持手动。两项均不加入受管全局清单，不从历史备份自动恢复。
- 路径存在但为链接、目录联接、普通文件或缺少 `SKILL.md`，以及 ID 不符或策略冲突时，检查返回非零，停止本批策略写入。保留原件供核对。

视觉插件只提供手动入口 `$codex-design-visuals:photo-story`，不因上传照片自动启动。其他入口默认仅手动，包括新发现的技能、系统技能、同名副本及可能连续加载多个手册的长流程。评估新增自动项时，说明具体收益、触发边界、必要组件和额外上下文成本。入口长度只用于筛查，实际消耗还取决于引用、工具返回和媒体内容。未经用户同意不扩大自动范围。

## 换机与更新验收

1. 在目标电脑完成工具箱 **2** 后，按实际来源、ID 和启用版本盘点。工具箱 2 自 v2.5.0 起按主机最新发布的个人快照同步用户技能文件。不要把缓存、账号、凭据或本机专用文件放入同步范围。
2. **仓库受管范围**由[能力清单](../tools/config/codex_capabilities.json)和[全局同步脚本][even-global-skills]共同约束。目前 73 项的 `automaticSkills` 为空，全部仅手动。不要把表中的插件或额外用户入口直接填进该数组。运行 `python -I -B tools/lib/global_skills.py check` 可只读核验这一范围。
3. **系统和插件入口**由菜单 2 在同步末尾按[触发清单][even-skill-triggers]恢复。用户技能的触发设置随主机快照保留，接收端不再重写。只读检查运行 `python -I -B tools/lib/skill_triggers.py check`。按上表区分缺少和可选未安装，不安装、不用同名副本顶替。当前版本优先按同一插件目录内的 `latest` 联接识别。版本不唯一且无法确定时，各副本暂按手动处理并提示复查。其他目录链接跳过并提示。插件缓存只反映当前安装状态，不作为分发源。
4. 完全退出并重开 Codex，再用工具箱 **3** 检查环境和 MCP。另行回读触发字段，并在新会话核对可用入口。仅在用户目录已安装 `code-review` 时用明确审查代码的请求检查该入口。两项均未安装时，确认同名插件不会自动加载。用普通对话检查无关入口未加载，用 `$systematic-debugging` 检查手动调用。只读核验不执行付费生成、发布、推送或外部写入。
5. 分别报告自动、仅手动、缺失、冲突和未验证项。按目标机实际清单计数，不把某一台电脑的总数作为验收门槛。区分文件已配置与运行时已验证。更新覆盖设置时按以上步骤复查。

菜单 2 的系统与插件触发步骤只在有差异时备份到当前用户的 `.codex/backups/skill-trigger-tuning/<独立目录>/`，校验后仅更新 `agents/openai.yaml` 的触发字段，缺文件时新建。额外入口若需保留明确的本机例外，可在该 YAML 中单独写一行 `# codex-design: keep-trigger`。例外与目标不符、策略重复或无法安全合并时，本批恢复停止并报告，已完成的前序部署步骤保留。只读检查发现需恢复的差异时返回非零退出码。

触发 Skill 不授予额外权限。网络、文件写入、安装、外发、提交和推送仍遵循[仓库规则](../AGENTS.md)与当前用户授权。

[even-global-skills]: ../../Even-Platform/tools/lib/global_skills.py
[even-skill-triggers]: ../../Even-Platform/tools/lib/skill_triggers.py
