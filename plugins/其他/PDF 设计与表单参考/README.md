# PDF 设计与表单参考

使用本机已有 PDF 设计原稿处理报告排版、表单字段与输出检查，明确实际依赖。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 12 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

根据任务选择 PDF 生成、AcroForm 填写或排版调整，读取相关参考和脚本。使用实际可用的 ReportLab、pypdf、PyMuPDF 或已安装 PDF 工具；先确认依赖，再执行代码。提取文字不等于保留排版；填写表单不应意外丢失字段。渲染并核查代表页，未渲染时明确说明。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
