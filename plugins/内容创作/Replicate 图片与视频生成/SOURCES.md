# 来源与实现范围

官方 GitHub 仓库：replicate/replicate-python。固定提交：d2956ff9c3e26ef434bc839cc5c87a50c49dfe20。源码/示例与原许可证（Apache-2.0）实际保存在 source-archive/sources.zip，逐文件 SHA256 记录随包提供。

本仓库依据官方接口实现独立 Codex MCP 适配器，没有把官方 Python SDK 源码直接当成可独立运行的 Codex 插件。主动适配代码 MIT；归档代码和本机原稿各自权利不变。ComfyUI 工作流同时结合用户已有本机桥接程序；未分发 ComfyUI 服务端、模型权重或第三方云服务。

没有调用或修改客户的 Codex 模型供应商配置；云服务凭证独立配置。
