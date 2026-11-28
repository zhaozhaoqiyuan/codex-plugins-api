---
name: statistical-analysis
description: 对本地数据计算均值置信区间、两组差异和相关性，说明样本排除、方法假设与解释边界。
---

# 统计检验与实验评估

先确定研究问题、观测单位、字段、独立或配对关系，以及用户要估计的量。使用本插件 MCP mean_confidence_interval、compare_numeric_samples、correlate_columns 执行计算，不能靠语言估算 p 值或置信区间。

均值区间用 Student t。两独立组均值差默认 Welch；配对检验只保留同一行两字段都有效的样本，先核对配对是否真为同一对象。Mann-Whitney 为两组秩/分布比较，不能普遍解释成中位数或均值检验。Pearson 针对线性相关，Spearman 针对秩相关。小样本、偏态、聚类、重复测量或明显异常值要明确方法适用性；不能用一次正态性检验机械选择方法。

报告实际样本量、缺失/非数值排除数、估计值、区间和 p 值，配对样本另报完整对数。相关与观察性差异不证明因果，p 值不是假设为真的概率；未调整多重检验时明确说明。常数数据、样本不足或溢出时报告工具拒绝原因，不制造有效结果。默认 CSV 保留字符串编号，前导零字段不视作数值。输入公式使用已有缓存，不重算。

选择方法不明确时参考 [GitHub 开源检验选择指南](references/test_selection_guide.md)；需要核对假设时读 [假设与诊断](references/assumptions_and_diagnostics.md)。这些参考中的 pingouin、statsmodels 等示例不是本插件已安装工具；当前 MCP 只承诺上述 SciPy 方法，不自动安装参考中其他库。具体来源、固定版本和许可证见 SOURCES.md。
