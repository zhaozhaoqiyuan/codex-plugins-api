# 来源与适配范围

实际来源为用户本机已下载的 landing-page-generator，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

用户本机原有技能，保留原有许可与元数据，不替原稿增加开源许可。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

依据产品、受众、目标动作和现有品牌编写 HTML/CSS/JS 或用户项目框架代码，包含响应布局与可访问表单。缺少图像/视频服务时使用用户素材、CSS 或明确占位，不假装已生成媒体。不自动部署或创建收费资源；用户要求部署时使用实际可用平台和既有授权。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
