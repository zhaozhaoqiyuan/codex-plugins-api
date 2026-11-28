---
name: presentation-workbench
description: "创建或修改可编辑商务 PPT、周报汇报、双栏对比、图表表格和本地图片幻灯片时使用。"
---

# PPT 汇报制作

先确定受众、讲述目标和已有资料；可从材料直接制作，不强制问齐所有字段。build_business_presentation 支持 content、two_columns、chart、table、image 布局和 blue/green/charcoal 主题。每个方案自动生成封面；模板中的已有幻灯片保留，新页附加其后。图表需要具体数值，禁止编造指标。

用 inspect_presentation 检查页数、文本、备注与图表索引。修改现有图表用 update_presentation_chart，slide 和 shape 均从零开始。所有操作写新文件。工具生成可编辑的基础商务版式，未提供渲染预览；长文字和字体替换需要在客户软件中检查，不能声称已视觉验收。
