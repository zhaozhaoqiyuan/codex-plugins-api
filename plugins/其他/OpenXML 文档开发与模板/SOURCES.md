# 来源与适配范围

实际来源为用户本机已下载的 minimax-docx，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

用户本机原有技能，保留原有许可与元数据，不替原稿增加开源许可。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

先按任务选择原稿中的 .NET/OpenXML、模板或 PDF 转换路线，读取相应 Samples 和 csproj。检查 .NET SDK 与所需 NuGet 依赖后，在工作区副本编写/执行；不自动运行原环境 setup 脚本。可使用实际存在的本地 Word 工具或标准 python-docx 作为替代，说明差异。保存新文件并检查段落、表格、样式和渲染；不能把成功生成当作视觉检查完成。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
