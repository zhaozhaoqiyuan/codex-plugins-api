# 内容创作

本分类发布 8 个 Codex 插件、9 个主动技能、5 个本地 MCP 服务、23 个 MCP 工具，结合本机技能和 GitHub 项目。文本技能使用客户当前 API 模型；媒体生成连接客户独立授权的图片/视频服务或本地 ComfyUI，不依赖 ChatGPT 账号连接器。

| 中文目录 / 显示名称 | 插件 ID | 能力与来源 |
| --- | --- | --- |
| 内容策划与文章写作 | content-writing | 选题、文章与改写；本机 hot-topic-tracker，GitHub DAIR.AI 提示/信息提取方法 |
| 商务沟通与客户文案 | business-copywriting | 商务邮件、产品介绍和跟进草稿；本机 b2b-lead-engine 适配，GitHub 提示方法 |
| 图像提示词与创意 | visual-prompt-design | 文本提示词、构图与备选创意；本机 cn-image-prompt-optimizer、image-creator 及 GitHub 提示方法 |
| 离线演示文稿 | offline-presentations | 单文件 HTML 幻灯片；实际携带 reveal.js 5.2.1，结合本机四套 PPT/HTML 技能 |
| OpenAI 图片生成与编辑 | openai-image-generation | 依据 openai/openai-python 官方图片接口源码适配；真实图片生成、本地素材编辑、任务记录及文件保存；独立 CODEX_IMAGE_API_KEY |
| fal 图片与视频生成 | fal-media-generation | 依据 fal-ai/fal 官方队列客户端适配；按模型提交图片/视频、查进度、请求取消及下载；需要 FAL_KEY |
| Replicate 图片与视频生成 | replicate-media-generation | 依据 replicate/replicate-python 官方接口适配；查看输入 schema、提交模型/固定版本、查进度及下载；需要 REPLICATE_API_TOKEN |
| ComfyUI 本地图片与视频 | comfyui-media-generation | 结合 Comfy-Org/ComfyUI 官方 API 示例及用户本机已有桥接工作流；实际运行本地图片、Wan 2.1 视频或用户 API workflow；需要引擎、模型、节点及硬件 |

本分类共归档 33 个原稿/源码/资源文件，实际保存在各插件 source-archive/（含新增包 sources.zip 内文件）；来源、固定 GitHub 提交、逐文件 SHA256 和原许可证随包上传。旧平台名称、frontmatter 和工具要求保留在原稿中，不进入 Codex 主动入口。

离线演示文稿工具支持 1～60 页结构化文本、列表、备注和本地 PNG/JPEG，内联脚本、样式和图片，无 CDN/字体下载。输出新 HTML，拒绝覆盖。图片路径受 allowedRoot 约束，每张最多 10MiB；输入文本长度受限，避免把长文直接挤进幻灯片。备注保存在文件中，没有独立演讲者视图插件。HTML 不等于可编辑 PPTX；本工具没有自动导出 PPTX/PDF。

图像提示词插件继续用于文字创意；新增四个媒体插件提供实际生成接口。云端需对应服务密钥、模型权限与余额，文本聊天 API 可用不代表图片/视频权限已开通。OpenAI 模型由客户选定当前可用名称；fal 和 Replicate 的模型输入按各自当前文档/schema，不硬编码过期模型。图生视频在模型支持且输入符合要求时可通过图片 URL 等字段使用；这两个适配器不自动上传本地素材。ComfyUI 不需要云端账号，但插件本身不包含服务端、模型权重或第三方节点。

所有新增 MCP 在缺少云密钥或本地后端时均可启动；实际使用时报告缺项。独立 JSON 配置、任务记录和日志在 %LOCALAPPDATA%/CodexApiPlugins/，不会因插件代码更新而覆盖。提交只执行一次，结果不确定时提示 submission_unknown，避免自动重试造成重复费用。下载检查服务 CDN、实际文件格式、100MiB 上限和客户 allowedRoot，拒绝覆盖。各插件 config.example.json 和 references/API.md 提供配置字段与能力边界。

新增媒体验证：四个 MCP 共 22 工具的真实协议与本地 HTTP 契约测试，覆盖无密钥启动、同步图片、异步图片/视频、编辑素材、任务恢复、取消请求和下载校验。云端契约测试使用隔离模拟服务，不代表已调用付费云模型。ComfyUI 已通过新 MCP 实际生成 512×512 PNG 和 256×256、5 帧、16fps 的 H.264 静音 MP4，并验证真实文件解码。该短片用于低资源链路验收，不代表所有工作流或生成质量已验证。详细证据见[媒体生成验证](媒体生成验证.md)。

商务文案只起草，不自动发送、抓取联系人或登录第三方平台。热点与最新事实需实际检索；不可联网时说明资料时效。

添加市场显示目录；批量安装和自动更新执行根 install-all.cmd。验证结果见[验证记录](验证记录.md)。
