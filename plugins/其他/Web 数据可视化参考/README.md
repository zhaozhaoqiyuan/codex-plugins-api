# Web 数据可视化参考

根据原有图表与数据叙事资料实现交互可视化，核对数据单位、筛选与图形含义。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 18 个源主题和 164 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

交互页面运行需要其项目依赖；数据和可视化结果需要实际验证。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
