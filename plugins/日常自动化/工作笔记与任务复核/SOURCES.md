# 本机原稿与 GitHub 设计参考

本机 open-memory-system（原稿声明 MIT）及 OpenClaw 使用/自动化原稿实际保留于 source-archive/。原始脚本使用的 /root/.openclaw 路径、Hook、Cron 和平台初始化不执行。主动 Python MCP 重写为本地独立 JSON 笔记、显式保存/检索/读取，并保留客户代码外的数据。

设计参考 GitHub modelcontextprotocol/servers 的 memory 实现，核对提交 b502fd9fc711de7285977396db3b8a732d1c9f64；只参考存储/查询边界，未复制其源码或文档，也未将上游多工具知识图谱改称本插件能力。本插件不依赖其 Node 服务、嵌入 API 或云数据库。

具体原稿和 SHA256 见 LOCAL-SOURCES.md 和 local-source-hashes.json。本仓库只对新增适配代码声明 MIT。
