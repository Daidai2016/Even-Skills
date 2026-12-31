# 照片故事化转绘

[技能目录](../CATALOG.md) · [源码目录](../../../AI_Skills/Graphic_Design/skills/photo-story/) · [入口文件](../../../AI_Skills/Graphic_Design/skills/photo-story/SKILL.md) · [使用条件](../THIRD_PARTY.md)

给一张有权处理的照片，指定画幅、必须保留的主体关系和一种技法。生成图片还需要图像编辑能力。该入口与 [Graphic_Design 共享资料](../../../AI_Skills/Graphic_Design/references/) 配套，单独复制入口目录会缺少参考文件。

## 在已有完整视觉插件时试用

> $codex-design-visuals:photo-story 把这张窗边静物照转成水彩。保持原比例、杯口椭圆、书页前后关系和左侧光向。只调整边缘与纸张质感，另存一张预览。

把原照和预览缩放到同宽，先核对杯口、书角与窗框三个位置，再看颜料边缘。若构图发生变化，减少允许调整项后重试。

**获取范围**　[视觉插件清单](../../../plugins/codex-design-visuals/.codex-plugin/plugin.json)标示版本 0.10.0。只下载仓库时可查阅源文件，尚不能直接按完整市场包安装。参阅[插件结构](../plugins/README.md)与[技法来源](../../../AI_Skills/Graphic_Design/references/routes/photo-story/NOTICE.txt)。
