# 技能维护清单

[首页](../../README.md) · [技能目录](CATALOG.md) · [开发与贡献](CONTRIBUTING.md) · [下载与版本](DOWNLOAD.md)

按本次任务选择一节。自用实验验证完即可保留在本地。只有准备独立分享时，才需要走候选登记、验收和发布审批。

## 日常开发

- 先查[技能目录](CATALOG.md)和[来源与许可](THIRD_PARTY.md)。用稳定 ID 区分技能，按[隔离开发说明](distribution/DEVELOPMENT.md)在 `work/component-tests/<id>/` 放实验副本与脱敏用例。
- 独立技能维护 `AI_Skills/` 下的源文件、界面配置和相对引用。改共享资料前先查[插件边界](plugins/README.md)和受影响的技能。保留旧路径，不直接修改安装副本。
- 在空白项目验证显式调用、正常输入、缺项、冲突和移除后的表现。同名入口先停止。记录适用环境、失败输入和恢复步骤，原始证据留在本地。
- 要纳入仓库时，按[贡献说明](CONTRIBUTING.md)补齐用法、示例、测试、来源和更新记录。受管清单、插件和默认入口单独评估。

## 下次修改大画面制作与交付预检时

[当前候选 v0.1.3-r1](DOWNLOAD.md)仅供内部验收。随包说明保留源码冻结时的状态。Windows 11 与 Codex CLI 的合成用例覆盖了 16 项、34 次宿主回归，未验证其他宿主。另用三画板报告做了 8 次联动，计算和判断均符合预期，8 张差异表都保留了五列单位，严格格式检查通过 5 张。

- [ ] 固定判定格为“符合 PASS”“不符合 FAIL”“风险提示 WARN”或“待确认 UNKNOWN”。把来源和条件移到名称列或表注，保留冲突双方的读数。重点回归原订单、缺容差和手填冲突。
- [ ] 统一画板报告指引。重新检查，查看并手动复制报告，按原编号复核。复制前脱敏，另附订单和容差。避免提示用户导出报告。
- [ ] 用[离线测试](tests/large-format-preflight/test_preflight.py)的 `--table` 检查原样复制的九列表格，再核对数值、正负号和判断依据。保留缺订单及缺容差的待确认结论，复查 +2 mm 边界与 −100 mm 高差。

## 准备独立分享时

1. 从仓库根目录运行以下只读检查，按需替换组件 ID。先查复用关系和历史版本，再按[分发工具说明](distribution/README.md)登记新修订、独立构建和校验。保留已登记配方与原包。

   ```sh
   python -IB docs/public/distribution/build.py version-impact large-format-preflight
   python -IB docs/public/distribution/build.py version-check
   ```

2. 按[验收手册](distribution/HOST_TESTING.md)核对同一修订的原包、宿主结果和人工审核。逐项确认[来源与用途授权](distribution/RIGHTS.md)，包括代码、文档、商用和转发范围。
3. 复核当前快照和[发布审批](distribution/RELEASE.md)。未完成的检查保留待核。候选包、测试记录和审批材料只留本地，发布须另行决定。

## 更新公开下载页时

- 对照首页、下载页、[兼容性](COMPATIBILITY.md)和[英文简介](README_EN.md)，核实版本、依赖、文件影响和暂缓范围。使用合成样例，区分示意图与宿主截图。
- 检查公开源码 ZIP 和单项入口。新增或切换候选时，用分发工具逐个验证当前 ZIP，再按版本登记表中当前修订的 `artifacts` 更新[候选校验清单](SHA256SUMS.txt)。仅列同名 ZIP，排除历史修订、暂停项和源码压缩包。
- 正式授权、验收和发布完成后，再将相应入口指向可下载的正式版本。勿链接本地构建目录或未发布的附件。
