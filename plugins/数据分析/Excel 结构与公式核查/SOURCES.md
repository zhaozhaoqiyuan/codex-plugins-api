# 来源与修改

真实代码来自用户本机 minimax-xlsx/scripts/formula_check.py，原稿 SPDX-License-Identifier 为 MIT。原稿及模板、参考和其余脚本完整归档，SHA256 见 local-source-hashes.json。

主动 vendor 副本修正：workbook 关系的根绝对路径和相对路径解析；跳过外部工作表关系；工作表/名称大小写兼容；处理引号工作表名及公式字符串常量。Codex MCP 外层补充 ZIP 限制、只读结构统计、缺失共享公式主单元格检查和有上限的发现输出；名称检查仍为启发式。

对外提供 Codex 原生包格式和本地 MCP，不依赖原平台、LibreOffice 或 ChatGPT 账号。基础 MCP SDK 来自 GitHub modelcontextprotocol/python-sdk，对应固定 mcp==1.26.0，完整依赖按 SHA256 锁定。
