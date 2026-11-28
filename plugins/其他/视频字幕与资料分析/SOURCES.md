# 来源与适配范围

实际来源为用户本机已下载的 video-understanding，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

用户本机原有技能，保留原有许可与元数据，不替原稿增加开源许可。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

先区分实际获得的字幕、章节、视频帧和仅有标题/简介的资料。只有标题或链接时不能声称已观看视频。使用用户提供的字幕或合法可访问的数据生成摘要、时间线和待核查点。需要转写或多模态理解时核对当前 API 模型与工具能力，缺少后端就明确说明，不能把原稿的 web_fetch 等名称当作必定存在的工具。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
