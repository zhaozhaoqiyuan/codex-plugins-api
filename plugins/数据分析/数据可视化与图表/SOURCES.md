# 开源来源与适配

GitHub： https://github.com/matplotlib/matplotlib
固定版本：v3.10.8
标签解析提交：4c67981258aebe692f58a27e760de9f417db9bae

Matplotlib 作为真实代码依赖通过 requirements.lock.txt 中已核验的 Windows CPython 3.12 wheel 和 SHA256 安装。上游库不作源码修改；本仓库新增 Codex 插件清单、本地 MCP 封装、技能入口和启动器。此包不是上游官方发布的 Codex 插件。上游许可证保留在 UPSTREAM-LICENSE，wheel 内保留全部依赖许可证。

数据不向这些 GitHub 项目或模型以外服务发送；本地 MCP 使用客户指定文件。客户在对话中选择让模型处理数据时遵循其既有 API 配置。
