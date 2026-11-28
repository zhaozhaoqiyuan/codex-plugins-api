# 原生表格文件技能适配

收录原生表格技能的数据与排版方法，在 API 环境中处理本地表格并核对公式结果。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 2 个源主题和 36 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

可用时使用 Codex workspace dependencies；否则选择已安装的表格 MCP、openpyxl 或项目工具。Google Sheets 导入和原生 artifact_session 不作为必需步骤；明确写入公式和实际重算结果的区别。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
