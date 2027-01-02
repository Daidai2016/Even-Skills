# 快速上手

[首页](../../README.md) · [获取源码](DOWNLOAD.md) · [图解示例](PREVIEWS.md) · [详细说明](INSTALL.md)

## 比较「山间来信」的三种排法

只想了解效果，可以直接看[排版示意图](assets/previews/chinese-lettering.png)和[练习项目](examples/README.md)。下面的文字练习无需图像工具、Python 或完整插件。

1. 核对[使用条件](../../LICENSE)。确认有权试用后，在空白项目中检查宿主是否支持 `.agents/skills/`。
2. 下载[源码 ZIP](https://github.com/Daidai2016/Even-Skills/archive/refs/heads/main.zip)，解压并复制整个 [chinese-lettering 目录](../../AI_Skills/chinese-lettering/)到该项目的 `.agents/skills/`。如果已经有同名目录，请换一个空白项目。
3. 检查下列两个文件的位置。在项目里重新打开会话，确认技能列表只有一个预期来源。

```text
.agents/skills/chinese-lettering/SKILL.md
.agents/skills/chinese-lettering/agents/openai.yaml
```

4. 复制下面这一行，确认助手实际调用了该技能。

```text
$chinese-lettering 用“山间来信”做茶叶纸签。比较竖签、方印和横向刊头三种排法，逐一说明字间留白和缩小后的风险。只写文字方案。
```

**核对结果**　每种排法都应保留原字和字序，并解释缩小时「间」与「信」是否容易辨认。只收到相似回答时，还要核对技能调用记录。

试用结束后，仅移出自己放入的测试目录，刷新会话检查列表。照片转绘与视频工具另见[兼容性](COMPATIBILITY.md)。

[常见问题](FAQ.md) · [兼容性与验证范围](COMPATIBILITY.md)
