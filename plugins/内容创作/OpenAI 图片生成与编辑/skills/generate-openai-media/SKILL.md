---
name: generate-openai-media
description: 通过独立图片 API 生成或编辑图片，保存真实图像文件并保留任务记录。
---

# OpenAI 图片生成与编辑

使用本插件 MCP 实际生成并保存媒体。先用 media_backend_status 查看配置；按用户已经给出的用途、素材、尺寸和风格准备请求。阅读插件根目录 references/API.md 了解输入、配置和限制。

OpenAI 输入 prompt；可选 size/quality/background/output_format/output_compression，单次 n=1。image_path 指向本地图片时调用编辑接口，mask_path 可选。model 必须是客户当前账号实际可用的图片模型，不能沿用已退役模型名称。

云端生成可能收费；用户授权生成并选择服务后只提交一次。用户只是问方案或配置时不提交任务。图片编辑会把指定素材发送给所选服务，沿用用户指定的服务与授权范围；不要擅自改成另一家服务。缺少服务密钥时给出具体变量名，不读取或复用 Codex auth.json、API 密钥或模型配置。图片服务的密钥和 API 地址是独立设置。

submit_media_job 返回本地 job_id；长任务通过 get_media_job 逐次查询，避免密集轮询。submission_unknown 表示提交结果不确定，应先查服务控制台或本地引擎，不能自动重复提交产生重复费用。失败、取消请求、排队和完成必须明确区分；取消请求不代表退款或已经取消。

只有真实成功且列出 assets 后才用 save_media_asset 保存到绝对本地新路径。先核对实际格式，图片可为 PNG/JPEG/WebP/GIF，视频可为 MP4/WebM，最多100MiB。拒绝覆盖，保留输入。按工具返回的真实文件路径交付；本地文件工具可用时检查代表性图片或视频帧与元数据，尚未视觉检查就明确说明。提示词、返回的任务 ID、模拟测试或接口接通不能冒充最终生成文件。

本机已有图像/故事/证件照技能以及 GitHub 接口原稿是参考资料，不执行其旧平台媒体后端、初始化或自动发布要求。需要时用 scripts/read-source.ps1 读取归档；不要把原稿中的工具名当作当前可用工具。外部发布和发送仍遵循当前用户授权。
