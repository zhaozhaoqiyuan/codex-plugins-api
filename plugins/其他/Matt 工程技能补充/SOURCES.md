# 来源与适配范围

实际来源为用户本机已下载的 mattpocock-remainder，原稿、代码和资源保存在 source-archive/，全部文件哈希见 local-source-hashes.json。

上游仓库/地址：https://github.com/vinvcn/mattpocock-skills-zh-CN；原包版本：1.3.3；原包许可声明：MIT。原 manifest 和原有 LICENSE/NOTICE 同时保留。

本包是 Codex API 技能适配版，提供方法、源文件和可用环境下的执行指导。没有把原服务端/云账号能力复制为免配置能力，不自动启动原 MCP、注册 .app、执行 hooks 或平台初始化。

已在编程开发上传的五个源技能目录不重复归档。本包保留其余工程、沟通及原包试验资料；试验资料不作为已稳定发布功能。只选择用户当前任务相关方法，不执行原平台初始化、自动分支或委派代理。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
