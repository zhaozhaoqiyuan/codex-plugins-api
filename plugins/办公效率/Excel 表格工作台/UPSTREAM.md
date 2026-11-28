# 开源来源与适配

上游：https://github.com/haris-musa/excel-mcp-server
测试来源提交：aa9c33d65d3967dd31723d165aa0526ccc952feb
实际运行固定 PyPI 发布包：excel-mcp-server==2.3.7，全部依赖和轮子 SHA256 见 requirements.lock.txt。包内实现直接运行，不宣称重新实现上游全部功能。许可证 MIT，保留 UPSTREAM-LICENSE。

本仓库适配：Codex .codex-plugin/plugin.json、市场登记、中文技能、stdio 入口、独立配置、依赖准备与启动日志。只开放常用办公工具组；未开放宏写入。allowedRoot 转交上游 Settings.allowed_dirs 实施文件边界。
