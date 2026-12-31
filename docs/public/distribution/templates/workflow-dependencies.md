# 评审与脚本校验

## 只做内容评审

提供目标、输入、输出、评价及失败记录。助手可以基于这些资料提出复测建议，不需要 Git 或 PowerShell。

## 运行结构校验

随包脚本适用于具备 Git 和 Windows PowerShell 的测试环境，需要能找到 `git.exe`。脚本按当前 Git 根目录解析相对路径。只在本地新建的独立示例仓中试用，避免误用外层仓库。测试前阅读脚本并按本机执行策略处理。

从解压包的外层目录打开 PowerShell，首次试用可按以下顺序操作。`git init` 只在示例目录内建立本地 Git 记录，不需要提交或配置远端。

```powershell
Set-Location -LiteralPath .\example-project
git init
git rev-parse --show-toplevel
```

确认上一步输出的目录就是 `example-project`，然后执行以下命令。

```powershell
& ..\promote-creative-workflow\scripts\validate-promotion.ps1 -ExperimentPath experiments/example.md -PromptPath prompts/example.md -WorkflowPath workflows/example.md
```

实验记录必填。提示词和工作流至少提供一项。脚本只检查路径和必要标题，无法判定视觉结果或内容质量。示例目录与技能目录并列，安装技能时不要把示例仓一起复制进去。
