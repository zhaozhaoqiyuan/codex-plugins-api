# Codex API 用户插件市场

面向 Windows 10/11 x64 的 Codex API 用户。插件通过 Codex 技能、本地 MCP 和开源文档处理库提供功能，不依赖 ChatGPT 账号连接器，也不修改模型、API 地址或密钥。

## 客户一键安装

1. 先安装并配置好 Codex Desktop（含支持插件命令的 CLI）或官方 Codex CLI 0.171.0 及以上。
2. 在本仓库选择 **Code → Download ZIP**，解压到本地。
3. 双击根目录 **install-all.cmd**。它会添加 GitHub 市场、批量安装全部已发布插件，并为当前 Windows 用户配置自动更新。
4. 安装完成后重启 Codex 或开启新会话，使新插件的技能和 MCP 服务加载。

仅在 Codex 界面中“添加市场”会显示插件目录；批量安装及自动更新需要执行一次 install-all.cmd。首次准备环境需要访问 GitHub、python.org、pypi.org 和 files.pythonhosted.org。网络不可达时会记录错误，可恢复联网后重试。

## 已发布分类

当前共 **85 个 Codex 插件、101 个技能、20 个本地 MCP 服务、107 个 MCP 工具**。学习研究额外附带一个无需密钥的 Crossref 文献查询脚本。各分类结合用户本机已有技能与 GitHub 开源项目，保留来源、许可证和原稿。

| 分类 | 本批插件 | 状态 |
| --- | --- | --- |
| 办公效率 | 8 个插件，覆盖 Excel、Word、PPT、PDF、文档转换、数据理解和办公写作 | 已发布，见[完整清单](plugins/办公效率/README.md) |
| 学习研究 | 5 个插件，覆盖外语、计划自测、知识整理、论文阅读与文献检索 | 已发布，见[完整清单](plugins/学习研究/README.md) |
| 数据分析 | 5 个插件，覆盖透视整理、统计检验、图表、Excel 静态核查和业务分析 | 已发布，见[完整清单](plugins/数据分析/README.md) |
| 金融研究 | 5 个插件，覆盖财报估值、投资研究、市场复盘、数据来源与本地金融计算 | 已发布，见[完整清单](plugins/金融研究/README.md) |
| 编程开发 | 4 个插件，覆盖开发排错、审查重构、C/C# 维护和需求原型 | 已发布，见[完整清单](plugins/编程开发/README.md) |
| 内容创作 | 8 个插件，覆盖文章、商务文案、图像提示词、离线演示及 OpenAI/fal/Replicate/ComfyUI 图片视频生成 | 已发布，见[完整清单](plugins/内容创作/README.md) |
| 日常自动化 | 3 个插件，覆盖 GitHub 项目查询、本地文件整理和工作笔记复核 | 已发布，见[完整清单](plugins/日常自动化/README.md) |
| 其他 | 47 个 API 技能适配包，含本机剩余技能、开源技术资料和 4 个原生文件技能适配版 | 已发布，见[完整清单](plugins/其他/README.md) |

全部插件、技能、工具与原稿计数见[插件清单](插件清单.md)。

最终 GitHub 下载、技能加载、配置保留与更新测试见[验收记录](验收记录.md)。

## 更新行为

GitHub main 分支是版本源。安装器为当前用户建立登录时和每小时运行的 Windows 计划任务；联网后刷新市场，比较每个插件的 major.minor.patch 版本，仅安装更高版本，并自动安装本市场后续新增的插件。

- 安装候选版本之前准备依赖并执行健康检查，失败时跳过该插件，其他插件继续处理。
- 版本未提高时不会覆盖客户代码；日志会提示同版本内容改变。发布者必须提升 .codex-plugin/plugin.json 中的 version。
- 用户主动禁用的已安装插件，在后台更新中保持禁用。
- 下载、依赖或候选检查失败会保留已有插件并以非零退出码结束；下次检查重试。
- Codex 原生缓存安装按插件进行替换，不承诺整批插件同时切换。正在运行的 MCP 进程在重启/新会话后加载新代码。离线时继续使用已有版本，不承诺离线也保持最新版。

## 客户配置与日志

插件设置：%LOCALAPPDATA%\CodexApiPlugins\config\<插件名>.json

示例：

```json
{"allowedRoot": "C:\\Users\\你的用户名\\Documents"}
```

allowedRoot 为 null 时使用当前用户可访问的本地文件；配置目录与插件代码分离，更新不会覆盖它。配置仅限制插件的文件操作，不限制整个 Codex。

更新器设置、状态与日志：%LOCALAPPDATA%\CodexApiMarket\
插件依赖、运行环境与启动日志：%LOCALAPPDATA%\CodexApiPlugins\

日志包含时间、版本、代码哈希、步骤、退出码和错误路径。更新器不读取或输出 API 密钥。旧式插件目录内的 config/、.env、settings.local.json、config.local.json、.mcp.local.json 会在更新前备份并恢复；建议把自定义设置迁移到上述独立配置目录。

高级安装、检查更新与停用更新的命令见 [工具说明](tools/README.md)。

## 能力范围与验证

新增媒体插件可在缺少服务密钥、GPU 或 ComfyUI 时正常加载；实际生成分别需要独立图片/视频服务权限或本地引擎、模型与硬件。OpenAI、fal、Replicate 使用各自凭证，独立于 Codex 模型登录；云调用可能收费。ComfyUI 已实际生成并解码验证图片和短视频，云端部分验证了真实 MCP 和隔离 HTTP 契约，未调用客户付费模型。具体来源、配置和验证范围见[媒体生成验证](plugins/内容创作/媒体生成验证.md)。

本市场按 Windows x64、Python 3.12 和 Codex CLI 0.171.0 验证。Python 环境由启动器自动准备，依赖按 requirements.lock.txt 的版本及 SHA256 安装。首次联网准备成功后，文档处理在本地执行。办公写作由客户当前配置的模型完成，相关 API 调用遵循客户既有配置。

Office 工具生成可编辑的基本文档和幻灯片；基础 Office 工具保存 Excel 公式但不计算；新增 Excel 工作台提供上游支持的公式计算、图表和透视表。PDF 不含 OCR，不支持加密文档。文档转 Markdown 提取内容，不复刻原始排版。具体限制见 plugins/办公效率/README.md。软件与网络条件会变化，不作“任何电脑永不报错”的承诺。

开源来源及修改记录保留在各插件中。MarkItDown 集成来自 dorlanpabon/markitdown-codex（MIT），其余封装和安装工具采用本仓库 MIT 许可证。


“其他”分类提供技能适配入口和本机已下载原稿，不自动启用原生账号连接器、上游 MCP 或 hooks。CLI、SDK、GPU/设备与外部服务授权在实际使用时按需检查。原稿 ZIP 保存原始路径和逐文件哈希，内置 PowerShell 读取器避免深层 Windows 缓存路径导致的安装错误。
