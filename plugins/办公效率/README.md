# 办公效率

| 插件 | 标识与版本 | 功能 | 主要限制 |
| --- | --- | --- | --- |
| Office 文档助手 | office-suite 1.0.0 | Word 创建与读取、Excel 创建/单元格编辑/读取、PPT 创建与读取 | 基础排版；不计算 Excel 公式；不含 Office 渲染 |
| 文档转 Markdown | markitdown 1.0.0 | PDF、DOCX、XLSX、PPTX、旧 XLS、HTML、文本内容提取；长文分页 | 25 MiB 输入上限；不含 OCR；不保留原始版式 |
| PDF 实用工具 | pdf-toolkit 1.0.0 | 中文文本创建 PDF、提取、合并、选页拆分、PNG 渲染 | 不含 OCR；不支持加密 PDF；100 MiB/2000 页限制 |

三项均使用本地 stdio MCP，无需第三方账号或额外 API 密钥。环境：Windows 10/11 x64、支持插件命令的 Codex。首次自动准备 Python 和依赖需要联网。

一键安装：仓库根目录 install-all.cmd。客户配置位于 %LOCALAPPDATA%/CodexApiPlugins/config，更新时保留。
