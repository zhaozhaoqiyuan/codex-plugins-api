# 来源与适配范围

实际来源为用户本机已下载的 native-spreadsheets，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

上游仓库/地址：https://github.com/openai/openai；原包版本：26.1123.11515；原包许可声明：MIT。原 manifest 和原有 LICENSE/NOTICE 同时保留。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

可用时使用 Codex workspace dependencies；否则选择已安装的表格 MCP、openpyxl 或项目工具。Google Sheets 导入和原生 artifact_session 不作为必需步骤；明确写入公式和实际重算结果的区别。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
