# 内容创作

本分类发布 4 个 Codex 插件、5 个主动技能、1 个本地 MCP 工具，结合本机技能和 GitHub 项目。使用客户当前 API 模型，不依赖 ChatGPT 账号连接器。

| 中文目录 / 显示名称 | 插件 ID | 能力与来源 |
| --- | --- | --- |
| 内容策划与文章写作 | content-writing | 选题、文章与改写；本机 hot-topic-tracker，GitHub DAIR.AI 提示/信息提取方法 |
| 商务沟通与客户文案 | business-copywriting | 商务邮件、产品介绍和跟进草稿；本机 b2b-lead-engine 适配，GitHub 提示方法 |
| 图像提示词与创意 | visual-prompt-design | 文本提示词、构图与备选创意；本机 cn-image-prompt-optimizer、image-creator 及 GitHub 提示方法 |
| 离线演示文稿 | offline-presentations | 单文件 HTML 幻灯片；实际携带 reveal.js 5.2.1，结合本机四套 PPT/HTML 技能 |

本机原稿共 10 个文件，实际保存在各插件 source-archive/；来源、SHA256 和许可证随包上传。旧平台名称、frontmatter 和工具要求保留在原稿中，不进入 Codex 主动入口。

离线演示文稿工具支持 1～60 页结构化文本、列表、备注和本地 PNG/JPEG，内联脚本、样式和图片，无 CDN/字体下载。输出新 HTML，拒绝覆盖。图片路径受 allowedRoot 约束，每张最多 10MiB；输入文本长度受限，避免把长文直接挤进幻灯片。备注保存在文件中，没有独立演讲者视图插件。HTML 不等于可编辑 PPTX；本工具没有自动导出 PPTX/PDF。

图像提示词插件提供的是文字创意，实际图像生成仅在客户有可用工具且授权时执行。商务文案只起草，不自动发送、抓取联系人或登录第三方平台。热点与最新事实需实际检索；不可联网时说明资料时效。

添加市场显示目录；批量安装和自动更新执行根 install-all.cmd。验证结果见[验证记录](验证记录.md)。
