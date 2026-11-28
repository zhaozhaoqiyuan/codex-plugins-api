# GitHub 实际代码集成

来源 quantopian/empyrical，0.5.5 标签，提交 b8f59f9a0db062e01915c77927f2c8bf7e2739f9，Apache-2.0。实际抽取八个收益风险函数到 scripts/vendor/empyrical_subset.py，保留原版权头；文件头明确标识修改。

修改为仅保留这些函数及对应常量，nanmean/nanstd/nanmin 使用 NumPy 的等价 reducer，排除原包的数据源、可选网络库及滚动/其他函数；只接收已验证的本地一维浮点收益输入。DCF 和价格转换、本地文件边界、Codex MCP/技能入口由本仓库新增。许可证 EMPYRICAL-LICENSE。上游根目录在该提交无 NOTICE 文件。依赖 pandas/NumPy/MCP 按完整 SHA256 锁定。此包为本仓库 Codex 适配，不是 Quantopian 官方 Codex 插件。
