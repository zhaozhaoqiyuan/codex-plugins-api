---
name: office-data-insights
description: "理解 Excel/CSV 数据、计算指标、检查缺失重复异常、分组汇总、多表匹配或清洗生成报告时使用。"
---

# 办公数据理解

先 profile_office_data 看字段、规模、缺失、重复及样本。清楚说明分析单位、过滤范围和缺失处理，具体数值从工具计算结果取得；不凭样本推断全部数据。异常值用 IQR 规则标记，仅作为核查线索，不断言业务错误或因果关系。

clean_office_data 写新 XLSX，deduplicate_by 为 null 时不去重，空数组按全行去重。join_office_tables 要求两边连接键均唯一且非空，拒绝默默产生多对多结果；关注未匹配行。summarize_office_data 支持分组计数、合计、平均、最小、最大。create_data_report 生成字段统计与可选分组图表。

首行为唯一字段名，最大 50000 行、128 列，格式限 XLSX/CSV。CSV 可显式选择 gb18030 和分隔符；保留前导零编号。Excel 使用已有公式缓存，未计算缓存会计入缺失；不把缺失当零。复杂大数据应解释上限，不声称已处理全部。所有输出是新文件。
