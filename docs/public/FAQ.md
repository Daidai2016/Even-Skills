# 常见问题

[首页](../../README.md) · [获取源码](DOWNLOAD.md) · [图解示例](PREVIEWS.md) · [详细说明](INSTALL.md)

## 下载后怎么找不到技能？

先在空白测试项目核对宿主支持的搜索路径。常见问题是多套了一层解压目录，或者只复制了 `SKILL.md`。保留完整目录，重新打开会话，按[快速上手](QUICKSTART.md)确认加载来源。重名时停止，先核对已有目录。

## 插件目录里为什么只有清单？

完整插件由源码和共享资料组装。照片转绘需要视觉插件的参考资料。只复制入口会缺文件，参阅[插件结构](plugins/README.md)。工作流插件和独立评审技能选一个即可。

## 能直接生成图像或处理视频吗？

文字提案不需要图像生成能力。读图、转绘和渲染分别依赖宿主能力、接口和素材。视频推理还需两组本地模型，先读[运行条件](COMPATIBILITY.md)。仓库不附模型权重。

## 源码 ZIP 为什么对不上校验值？

[SHA256SUMS.txt](SHA256SUMS.txt)列出本地构建的当前候选 ZIP。GitHub 自动生成的源码 ZIP、单独下载的文件和历史候选不适用。请核对完整文件名与版本，在候选目录用 PowerShell 查询实际摘要。

```powershell
Get-FileHash -Algorithm SHA256 -Path .\*.zip | Format-Table -AutoSize
```

同名文件摘要不一致时停止使用，核对[版本记录](distribution/registry/versions.json)和来源。校验值不能替代授权或真实环境验收。

## 可以商用或转发吗？

请先看[使用与授权范围](../../LICENSE)，按文件和用途逐项确认。尚未发布独立安装包。

## 去哪里反馈？

通过 [GitHub Issues](https://github.com/Daidai2016/Even-Skills/issues) 提交版本、系统、复现步骤和预期结果。请使用合成样例，隐去客户名称、路径、账号及其他敏感信息。

可以复制[问题反馈模板](feedback/bug_report.md)或[功能建议模板](feedback/feature_request.md)，填好后粘贴到新建的 Issue 中。
