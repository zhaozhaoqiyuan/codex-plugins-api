# 数据分析

本分类发布 5 个 Codex 插件、6 个主动技能、4 个本地 MCP 服务（9 个工具）。面向 Windows x64 / Python 3.12 的 API 用户；不依赖 ChatGPT 账号连接器，不改变客户已有模型、供应商、API 地址或密钥。

| 中文文件夹 / 显示名称 | 插件 ID | 实际能力 | 来源 |
| --- | --- | --- | --- |
| 数据整理与透视 | dataframe-workbench | 宽转长、透视汇总、约束键关系的表格关联 | GitHub pandas 2.3.3；本机 excel-expert-assistant 原稿 |
| 统计检验与实验评估 | statistics-workbench | 均值 t 区间、Welch/配对 t/Mann-Whitney、Pearson/Spearman | GitHub SciPy 1.16.3；K-Dense 方法参考 |
| 数据可视化与图表 | data-visualization | 柱状、折线、散点、直方图；PNG/SVG | GitHub Matplotlib 3.10.8 |
| Excel 结构与公式核查 | xlsx-structure | 工作表、宏/外链标记、公式缓存、错误与引用静态核查 | 本机 minimax-xlsx MIT 代码实际集成 |
| 业务指标与分析报告 | business-analysis | 指标口径、证据核查、业务分析报告；2 个技能 | 本机 industry-research-report 适配，与开源数据工具协作 |

这些是本仓库封装和维护的 Codex 插件；pandas/SciPy/Matplotlib 是实际代码依赖，不称作这些项目官方发布的 Codex 插件。具体 GitHub 标签、提交、依赖 SHA256、许可证和修改说明见各插件 SOURCES.md、dependency-provenance.json。

## 安装与更新

在 Codex 添加本市场可以浏览目录。批量安装和自动更新需要运行仓库根目录 install-all.cmd；已使用该安装器的客户，后续联网更新会安装新增插件。新会话或重启后加载。首次联网下载固定依赖可能耗时数分钟，日志位置见根 README。

本分类输入表格支持 CSV/XLSX，核查另支持 XLSM。所有工具均使用本地绝对路径。最多 50000 行 / 128 列，每文件 100MiB；ZIP 展开总量受限。输出另存新文件并拒绝覆盖，客户配置在独立目录保留。

## 已验证范围与边界

- 公式只读已有缓存，不会重算；图表和分析输出是值数据，不承诺保留原工作簿样式、宏、外部链接或原生透视缓存。
- 关联拒绝缺失键和多对多展开；编号前导零保留，数字键与文本键不会自动统一。
- 统计报告实际有效样本、排除计数、方法及假设；未自动调整多重检验，不将观察性差异解释成因果。
- 图表中文使用系统可用字体；测试机微软雅黑正常，缺失字体会返回警告。趋势图按输入顺序绘制，需先核对排序。没有 CDN 或外部图像服务依赖。
- Excel 核查是静态候选问题检查，名称/工作表引用包含启发式规则；0 个发现不证明所有公式正确。
- 本机原稿只用于授权归档和适配，放在 source-archive/，不会作为额外技能加载；原稿中的旧平台命令不是客户运行依赖。

验证过程和结果见[验证记录](验证记录.md)。
