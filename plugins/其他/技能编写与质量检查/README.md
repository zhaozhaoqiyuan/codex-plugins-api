# 技能编写与质量检查

结合已有技能工程原稿创建或改进 Codex 技能，验证入口、资源路径及实际行为。

这是 API 技能适配版，支持使用现有模型读取方法、编写代码并在实际可用环境下执行。实际收录 1 个源主题和 6 个文件。原服务账号、SDK、CLI 或专用平台的要求见 compatibility.json，安装本插件不会自动安装这些服务。

创建 Codex 技能时使用 name/description 前置元数据、必要的资源和 agents/openai.yaml。让说明保留用户意图，只添加影响具体决策的内容。原稿中的平台初始化、强制测试流程与打包格式作为参考，不替代 Codex 格式。运行实际可用的语法/格式检查并验证代表性行为，不凭文件齐全宣称行为正确。

原生 .app、上游 MCP 自动启动和 hooks 未启用。原稿索引 source-index.json，哈希 local-source-hashes.json，许可与来源 SOURCES.md。


原稿存储：`source-archive/sources.zip` 按原相对路径保存完整字节，逐文件哈希仍见 local-source-hashes.json。此布局避免 Windows 深层缓存目录的长路径错误。source-index.json 的 path 对应 ZIP 内条目；用 scripts/read-source.ps1 -EntryPath 读取文本，或 -ExtractTo 指定不存在的短目录恢复原稿。读取只需 Windows PowerShell 内置 ZIP 支持，不要求额外 Python 包。
