# 视频拼接与合成

设计视频拼接流程、生成本地或浏览器合成代码，并核对输入顺序和输出文件。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 1 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

先用 ffprobe 核对素材编码、尺寸、帧率和音轨。编码兼容时可选择 concat demuxer，否则统一编码后拼接；使用参数列表和独立清单文件，不把文件名拼进 shell 命令。FFmpeg.wasm 是可选浏览器实现，需要浏览器和资源下载，不能承诺打开离线 HTML 就能运行。没有视频后端时生成可执行代码与明确依赖，不能声称已经交付视频。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
