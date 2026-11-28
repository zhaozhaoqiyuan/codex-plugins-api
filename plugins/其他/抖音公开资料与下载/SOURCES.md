# 来源与适配范围

实际来源为用户本机已下载的 douyin-download，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

用户本机原有技能，保留原有许可与元数据，不替原稿增加开源许可。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

原有 douyin.js 实际随包归档。执行前阅读脚本并检查 node、ffmpeg；显式指定本地输出目录，不使用原稿 /root 或 /tmp 默认路径。获取信息、下载及转写分别报告结果；SILI_FLOW_API_KEY 仅用于用户选择的转写，MINIMAX_API_KEY 仅用于可选分段。不得读取或复用 Codex 模型密钥。公开服务可能改变接口或限制访问；只处理用户有权访问和保存的素材。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
