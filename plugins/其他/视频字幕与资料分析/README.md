# 视频字幕与资料分析

根据真实字幕、章节和可访问的视频资料整理摘要与时间线，区分内容证据和元数据。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 3 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

先区分实际获得的字幕、章节、视频帧和仅有标题/简介的资料。只有标题或链接时不能声称已观看视频。使用用户提供的字幕或合法可访问的数据生成摘要、时间线和待核查点。需要转写或多模态理解时核对当前 API 模型与工具能力，缺少后端就明确说明，不能把原稿的 web_fetch 等名称当作必定存在的工具。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
