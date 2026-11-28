# Replicate 图片与视频生成

调用 Replicate 图片和视频模型，查看输入要求、跟踪任务并保存生成文件。

真实 Codex 插件：一个主动技能和一个本地 MCP 服务，安装/启动不要求云密钥、ComfyUI 或GPU。实际生成需要对应服务权限或本地环境，详见 references/API.md、config.example.json 和 compatibility.json。服务凭证与 Codex 模型配置分离，客户配置和任务数据在代码目录之外，更新保留。

来源结合 replicate/replicate-python 的固定官方源码与本机媒体资料；来源、许可、原稿 ZIP 与逐文件 SHA256 随包提供。

验证包括真实安装与 MCP 协议、本地 HTTP 契约测试，以及单独记录的 ComfyUI 实际生成。云端付费生成未用客户密钥测试，不将模拟输出当作真实云端生成。
