# 来源与适配范围

实际来源为用户本机已下载的 pptx-generator，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

用户本机原有技能，保留原有许可与元数据，不替原稿增加开源许可。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

创建新 PPTX 时可采用 PptxGenJS，修改模板时先检查 ZIP/XML 结构及关系。只在项目需要时准备对应 Node 包，不从原环境绝对目录加载。保留用户模板与可编辑文本，核对内容、页数和代表页渲染；无法渲染时说明尚未视觉验收。不调用原生账号的 Spaces 或 Google Slides 连接器。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
