# 抖音公开资料与下载

使用原有脚本处理公开抖音分享链接，核对下载权限、输出目录与可选转写依赖。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 4 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

原有 douyin.js 实际随包归档。执行前阅读脚本并检查 node、ffmpeg；显式指定本地输出目录，不使用原稿 /root 或 /tmp 默认路径。获取信息、下载及转写分别报告结果；SILI_FLOW_API_KEY 仅用于用户选择的转写，MINIMAX_API_KEY 仅用于可选分段。不得读取或复用 Codex 模型密钥。公开服务可能改变接口或限制访问；只处理用户有权访问和保存的素材。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
