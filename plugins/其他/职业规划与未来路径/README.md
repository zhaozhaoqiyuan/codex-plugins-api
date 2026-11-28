# 职业规划与未来路径

结合用户经历比较职业路径，生成行动计划、未来来信或可查看的本地报告。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 2 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

基于用户实际经历、时间、地点和约束比较职业路径，分别说明假设、成本、可验证步骤和调整条件。用户需要时生成本地 HTML 报告和未来来信；未来情境是推演，不是确定预测。不沿用原稿的强制语言或固定三条路径，按用户需要选择。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
