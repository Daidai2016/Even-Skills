---
name: even-blender
description: Blender 产品摄影、酒瓶包装建模、参考图还原、中文瓶贴、玻璃与金属材质、陈列、GPU 渲染、方案比较及 Adobe 后期交接。用于本机 Blender 操作或制作指导。
metadata:
  version: "2.0.0"
---
# Even Blender 2.0 · 商业视觉

先识别本次交付物、目标场景、锁定项和允许修改范围。已有明确要求就直接执行。多实例先核对进程、场景、对象及未保存状态。保留母版，在副本上工作。仅咨询时不改场景。

## 按需读取
从本文件所在目录选最相关的一篇。简单操作可直接完成。跨阶段工作进入下一阶段时再读相应文件。不要遍历全文，也不要默认启动整套流程。

| 任务 | 参考文件 |
|---|---|
| 瓶型、盒体、倒角 | references/hard-surface.md |
| 尺寸驱动、系列规格 | references/procedural-modeling.md |
| 排列、几何节点 | references/geometry-nodes.md |
| 瓶贴、中文、UV | references/uv-workflow.md |
| 玻璃、液体、烫金、纸 | references/materials.md |
| 材质诊断、配色对比 | references/lookdev.md |
| 影棚布光、反射 | references/lighting.md |
| 透视、构图、镜头 | references/camera-cinematography.md |
| 商超、展台、素材 | references/scene-assembly.md |
| 批量出图、采样、GPU | references/rendering.md |
| 分层、透明、Photoshop | references/compositing.md |
| 交付核查 | references/qa-review.md |
| 以参考图为目标还原 | references/reference-match.md |

## 执行约定
- 局部修改只动点名对象及属性。改共享材质前隔离副本。保持瓶型、已校对商标与中文、相机、布光、色彩管理和画幅，除非这些正是指定改动。只参考颜色的图片不触发全图还原。
- 预览、构图、比较用 EEVEE。产品摄影与材质确认用 Cycles + OptiX GPU 128 采样上限，商业终稿用 512。明确的交付尺寸优先。无 OptiX 时先报告，不擅自改用 CPU。
- 优先用现有桥接，核对工具能力。读取 get_scene_info，必要时 inspect_object，预览可用 render_preview。没有对应能力时使用本机 Blender 后台处理已保存副本，不能把磁盘状态当作未保存场景。不要自动运行外来项目脚本、上传客户文件或读取令牌。
- 普通修改默认一次小图复核，细字看原尺寸局部。复杂还原最多三轮，达标即停。只返回关键差异、产物、验证结果和未确认项。区分预览与交付，不把加载技能当作完成制作。
