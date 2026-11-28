# 文献检索与引用

Codex 技能型插件，版本 1.0.0，内部标识 `literature-search`。通过公开 Crossref 接口查找文献元数据并核对 DOI。

技能：`literature-search`。

## 安装与条件

使用本仓库根目录 install-all.cmd 批量安装，或在 Codex 市场安装本插件。支持具备技能和本地文件执行能力的 Codex API 模式，不依赖 ChatGPT 连接器，无额外服务密钥。模型调用仍按客户自己的 API 计费。

文献检索脚本需要联网访问 api.crossref.org。本插件不启动 MCP 服务，不修改模型或登录设置。不会自动同步第三方账户，也不包含语音测评、付费数据库或扫描 PDF 的 OCR。

使用示例和本机已有技能的适配范围见上一层 README.md 与 本机技能适配说明.md。
