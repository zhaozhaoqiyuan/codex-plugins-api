# OpenXML 文档开发与模板

结合已下载的 OpenXML 示例创建或修改 Word 文档，按现有运行环境检查输出。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 75 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

先按任务选择原稿中的 .NET/OpenXML、模板或 PDF 转换路线，读取相应 Samples 和 csproj。检查 .NET SDK 与所需 NuGet 依赖后，在工作区副本编写/执行；不自动运行原环境 setup 脚本。可使用实际存在的本地 Word 工具或标准 python-docx 作为替代，说明差异。保存新文件并检查段落、表格、样式和渲染；不能把成功生成当作视觉检查完成。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
