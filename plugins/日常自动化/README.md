# 日常自动化

面向 Codex API 用户的三个真实插件，使用 Codex 技能及本地 MCP。无需 ChatGPT 账号连接器；不改动模型供应商、API 地址或密钥。全部版本 1.0.0，共四个主动技能、三个 MCP 服务、九个工具。

| 插件文件夹 / 显示名 | 内部 ID | 已部署功能 |
| --- | --- | --- |
| GitHub 开源项目助手 | github-projects | 搜索公开仓库、读取单页 issue、读取 UTF-8 仓库文件；三个只读工具 |
| 本地文件整理 | local-file-workflows | 自然排序预览、SHA256 精确查重、保留源文件的校验复制；三个工具 |
| 工作笔记与任务复核 | work-notes | 显式保存、关键词检索、按 UUID 读取笔记；工作复核技能；三个工具 |

## 本机原稿与 GitHub 来源

实际上传本机 open-memory-system 的九个文件，以及 openclaw-assistant、openclaw-self-evolution-pack 各一个文件，共 11 个原稿。原稿在工作笔记插件 source-archive/，逐文件 SHA256 位于 local-source-hashes.json；主动技能经过 Codex/API 适配，原稿中的 OpenClaw 初始化、Hook、Cron 不执行。

文件自然排序真实使用 GitHub SethMMorton/natsort 8.4.0，保留 MIT 许可证并固定 wheel SHA256。GitHub 查询封装调用官方 REST API；工作笔记参考公开 MCP memory 的存储边界，未复制其源码或声称提供完整知识图谱。各插件 SOURCES.md 记录具体来源及修改范围；未擅自给无许可证的用户原稿添加 MIT。

## 使用边界

- GitHub 公开查询默认匿名，需要联网并受 GitHub API 限流；私有库由客户另设 CODEX_GITHUB_TOKEN 或 GH_TOKEN，绝不使用 Codex 模型密钥。固定 HTTPS api.github.com，超时 20 秒，429/5xx 最多三次尝试；遇到长 Retry-After 直接报告稍后重试。
- 仓库搜索最多十条，issue 工具只扫描第一页（最多 30 个 issue/PR 条目并过滤 PR），文件仅接受不超过 1MiB 的 UTF-8 文本。不是全仓库下载、完整审计或 GitHub 写入插件。
- 文件整理只检查单层目录，最多扫描 5000 项；查重最多 1000 个文件、复制最多 200 个，单文件最多 100MiB、单次共 500MiB。使用本地绝对路径，遵守 allowedRoot，拒绝 URL/网络共享和已有目标。复制中途失败时返回已完成清单及未执行数量，可能留下部分目标文件，用户核查后再用新名称重试；不自动删除、移动或重命名。
- 工作笔记只有用户要求记录时才保存。采用独立不可变 JSON 文件，默认在 %LOCALAPPDATA%/CodexApiPlugins/data/work-notes/，代码更新不会覆盖。同名标题创建新 UUID，不覆盖旧内容；支持关键词查询，没有自动整段对话捕获、嵌入 API、跨设备同步或自动备份。
- 笔记支持 CODEX_WORK_NOTES_DIR 指向本地绝对目录；CODEX_API_PLUGIN_CACHE 自定义缓存下使用 data/work-notes/。笔记为独立应用数据，allowedRoot 仅用于文件工具，不改变笔记存储。正文最多 8000 字符，编码后每条最多 32KiB；目录最多 10000 项。

## 安装与记录

从仓库根目录运行 install-all.cmd 批量安装并配置自动更新；单纯添加市场只显示插件目录。首次需要联网准备固定版本的 Python/MCP 依赖，之后本地文件和笔记操作无需账号或联网。

启动、依赖和异常日志在 %LOCALAPPDATA%/CodexApiPlugins/logs/；GitHub 请求另有 github-projects.requests.log，仅写受控的操作、状态、尝试次数，不写 Token、请求正文或返回内容。复制结果包含逐文件状态，笔记错误不输出正文。测试证据见[验证记录](验证记录.md)。
