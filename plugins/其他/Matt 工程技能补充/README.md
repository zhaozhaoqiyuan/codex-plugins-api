# Matt 工程技能补充

补齐已下载但尚未归档的 Matt 工程与沟通技能，按实际任务选择方法和验证步骤。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 34 个源主题和 164 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

已在编程开发上传的五个源技能目录不重复归档。本包保留其余工程、沟通及原包试验资料；试验资料不作为已稳定发布功能。只选择用户当前任务相关方法，不执行原平台初始化、自动分支或委派代理。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
