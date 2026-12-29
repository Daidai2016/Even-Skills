# Skill 来源与维护

单纯调用无需同步、打包或安装。维护先查[清单](../tools/config/codex_capabilities.json)相关条目的类型、来源、作用域及调用名（id 缺省取 name，核对 nested）。

## 从哪里修改

- snapshot 改 AI_Skills/ 下 sourcePath 指向的源，保留作者、来源和授权。
- github 按 repository、sourcePath、revisions 锁定提交。升级查来源、许可、依赖和同仓影响，保留已安装第三方正文。
- entry 只改清单 description、instruction，注明能力边界。
- local 的 HanBlend 只核对本机手动入口，不打包、下载或覆盖。技能与字体成品许可分查。
- 系统及第三方汉化只用[映射](../tools/config/codex_skills_zh-CN.json)和[本地化工具][even-localize-codex-skills]，不改 ID、正文、依赖、策略或快照。
- 触发核对 automaticSkills 和[各来源策略](../docs/SKILL_TRIGGER_POLICY.md)，同名不合并。增减条目核对[校验][even-global-skills]、映射及 README 数量与策略。
- 自建用稳定英文 ID 和中文界面。视觉按[架构](Graphic_Design/standards/VISUAL_SKILL_ARCHITECTURE.md)，晋级按[创意规范](../docs/AIGC_CREATIVE_RULES.md)，改规范同步核对工作流包内同名参考。

## 分发与验证

- 市场清单在 .agents/plugins/。分发变更递增 `plugins/<插件名>/.codex-plugin/plugin.json` 版本，核对入口、依赖和包内链接。实验留在 experiments/。
- 视觉源为 Graphic_Design/ 下 skills/、references/，工作流源为 promote-creative-workflow/。[打包][even-managed-skills]按 Git 索引路径读取工作区，核对新增文件已跟踪。只链接随包文件。
- 不直接编辑分发副本，不以安装目录或缓存为源。个人修改、未知版本或冲突保留并报告。同步前查备份，保留非受管文件。
- 在当前平台根按 PLATFORM_RULES.md“开发和验收”验证。分发时按[说明][even-platform-readme]生成并核对副本。分别记录结构检查、安装测试、真实素材验证与人工评审，未测不算通过。

[even-localize-codex-skills]: ../../Even-Platform/tools/localize_codex_skills.ps1
[even-global-skills]: ../../Even-Platform/tools/lib/global_skills.py
[even-managed-skills]: ../../Even-Platform/tools/lib/managed_skills.py
[even-platform-readme]: ../../Even-Platform/README.md#规范与生产
