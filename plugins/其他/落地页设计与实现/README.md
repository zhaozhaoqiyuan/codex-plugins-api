# 落地页设计与实现

根据产品和受众生成可编辑落地页代码，检查响应布局、表单与实际交付文件。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 1 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

依据产品、受众、目标动作和现有品牌编写 HTML/CSS/JS 或用户项目框架代码，包含响应布局与可访问表单。缺少图像/视频服务时使用用户素材、CSS 或明确占位，不假装已生成媒体。不自动部署或创建收费资源；用户要求部署时使用实际可用平台和既有授权。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
