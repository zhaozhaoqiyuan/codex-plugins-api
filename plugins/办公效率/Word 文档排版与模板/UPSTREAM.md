# 开源来源与适配

上游：https://github.com/GongRzhe/Office-Word-MCP-Server
固定提交：a3bbbb6d6167e68cf855d73ef7dc6cd8cfbfedba
保留源码：word_document_server/core/tables.py → scripts/vendor/word_tables.py（未修改）。实际使用其表格表头高亮、交替行背景辅助函数。MIT 许可证见 UPSTREAM-LICENSE。

其余工具为本仓库 Codex 适配：新文件输出、跨 run 模板填充、标题样式、页眉页脚、独立配置、MCP。没有搬运需要微软 Word 才能工作的 docx2pdf、原项目 HTTP 启动或全部上游工具。python-docx 来自 https://github.com/python-openxml/python-docx（MIT），版本见依赖锁文件。
