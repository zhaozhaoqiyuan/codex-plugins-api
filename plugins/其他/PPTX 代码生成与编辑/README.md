# PPTX 代码生成与编辑

使用已有 PptxGenJS 与 XML 工作流原稿生成或编辑幻灯片，核对页面与可编辑内容。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 6 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

创建新 PPTX 时可采用 PptxGenJS，修改模板时先检查 ZIP/XML 结构及关系。只在项目需要时准备对应 Node 包，不从原环境绝对目录加载。保留用户模板与可编辑文本，核对内容、页数和代表页渲染；无法渲染时说明尚未视觉验收。不调用原生账号的 Spaces 或 Google Slides 连接器。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
