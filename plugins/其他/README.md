# 其他：本机剩余 API 适用技能

本次新增 47 个 Codex API 技能适配插件，实际归档 4190 个原稿、代码和资源文件。它们来自用户本机已下载内容；已有插件不重复创建，Matt 已归档五个技能目录不重复复制。

**这是 API 技能版合集。** 技能可以使用客户现有 API 模型读取资料、编写代码并在实际可用环境下执行；有些功能按需需要独立 CLI、SDK、设备或服务凭证。上游原生账号连接器、MCP 自动启动及 hooks 不注册。文件装好和技能能加载，不等于所有外部服务已授权、所有运行环境已安装或全部业务功能已经验收。

原生来源的 Word、PDF、PPT、表格四个包同样收录了本地文件适配版；没有按“是否原生”排除。原文中的 Spaces/Google 在线连接器流程不作为这些本地适配版的功能。

| 插件文件夹/显示名 | 内部 ID | 原稿文件数 | 使用条件 |
| --- | --- | --- | --- |
| 视频拼接与合成 | extra-ai-video-merger | 1 | 先用 ffprobe 核对素材编码、尺寸、帧率和音轨。编码兼容时可选择 concat demuxer，否则统一编码后拼接；使用参数列表和独立清单文件，不把文件名拼进 shell 命令。FFmpeg.wasm 是可选浏览器实现，需要浏览器和资源下载，不能承诺打开离线 HTML 就能运行。没有视频后端时生成可执行代码与明确依赖，不能声称已经交付视频。 |
| 职业规划与未来路径 | extra-career-future-mirror | 2 | 基于用户实际经历、时间、地点和约束比较职业路径，分别说明假设、成本、可验证步骤和调整条件。用户需要时生成本地 HTML 报告和未来来信；未来情境是推演，不是确定预测。不沿用原稿的强制语言或固定三条路径，按用户需要选择。 |
| 抖音公开资料与下载 | extra-douyin-download | 4 | 原有 douyin.js 实际随包归档。执行前阅读脚本并检查 node、ffmpeg；显式指定本地输出目录，不使用原稿 /root 或 /tmp 默认路径。获取信息、下载及转写分别报告结果；SILI_FLOW_API_KEY 仅用于用户选择的转写，MINIMAX_API_KEY 仅用于可选分段。不得读取或复用 Codex 模型密钥。公开服务可能改变接口或限制访问；只处理用户有权访问和保存的素材。 |
| 落地页设计与实现 | extra-landing-page-generator | 1 | 依据产品、受众、目标动作和现有品牌编写 HTML/CSS/JS 或用户项目框架代码，包含响应布局与可访问表单。缺少图像/视频服务时使用用户素材、CSS 或明确占位，不假装已生成媒体。不自动部署或创建收费资源；用户要求部署时使用实际可用平台和既有授权。 |
| 六爻与传统文化娱乐 | extra-liuyao-bagua | 2 | 原 scripts/liuyao.py 已保留，可在阅读后作为简化示例执行。它不含完整节气历法和专业排盘校准，输出不能作为准确历法或确定未来事实。根据用户要求讨论传统文化和娱乐解读，不用命理替代医疗、财务或其他现实决策。只使用用户愿意提供的出生信息。 |
| OpenXML 文档开发与模板 | extra-minimax-docx | 75 | 先按任务选择原稿中的 .NET/OpenXML、模板或 PDF 转换路线，读取相应 Samples 和 csproj。检查 .NET SDK 与所需 NuGet 依赖后，在工作区副本编写/执行；不自动运行原环境 setup 脚本。可使用实际存在的本地 Word 工具或标准 python-docx 作为替代，说明差异。保存新文件并检查段落、表格、样式和渲染；不能把成功生成当作视觉检查完成。 |
| PDF 设计与表单参考 | extra-minimax-pdf | 12 | 根据任务选择 PDF 生成、AcroForm 填写或排版调整，读取相关参考和脚本。使用实际可用的 ReportLab、pypdf、PyMuPDF 或已安装 PDF 工具；先确认依赖，再执行代码。提取文字不等于保留排版；填写表单不应意外丢失字段。渲染并核查代表页，未渲染时明确说明。 |
| PPTX 代码生成与编辑 | extra-pptx-generator | 6 | 创建新 PPTX 时可采用 PptxGenJS，修改模板时先检查 ZIP/XML 结构及关系。只在项目需要时准备对应 Node 包，不从原环境绝对目录加载。保留用户模板与可编辑文本，核对内容、页数和代表页渲染；无法渲染时说明尚未视觉验收。不调用原生账号的 Spaces 或 Google Slides 连接器。 |
| 技能编写与质量检查 | extra-skill-creator | 6 | 创建 Codex 技能时使用 name/description 前置元数据、必要的资源和 agents/openai.yaml。让说明保留用户意图，只添加影响具体决策的内容。原稿中的平台初始化、强制测试流程与打包格式作为参考，不替代 Codex 格式。运行实际可用的语法/格式检查并验证代表性行为，不凭文件齐全宣称行为正确。 |
| 视频字幕与资料分析 | extra-video-understanding | 3 | 先区分实际获得的字幕、章节、视频帧和仅有标题/简介的资料。只有标题或链接时不能声称已观看视频。使用用户提供的字幕或合法可访问的数据生成摘要、时间线和待核查点。需要转写或多模态理解时核对当前 API 模型与工具能力，缺少后端就明确说明，不能把原稿的 web_fetch 等名称当作必定存在的工具。 |
| Superdesign 设计技能 | extra-superdesign | 19 | 实际生成与画布操作需要 Superdesign CLI 及用户自己的服务授权；无后端时可完成设计规格和项目代码。 |
| API 信任证据检查 | extra-eczid-api-trust | 9 | 本地 review.mjs 仅读取文件名和路径；不包含 ECZ-ID 远端验证服务。 |
| 1Password 接入与环境指南 | extra-1password | 12 | 实际账户操作需要安装并启用本地 1Password MCP，客户端连接需由 1Password 授权；Windows 不支持原稿中的本地 .env 挂载。包不自动注册该服务。 |
| AWS 开发与运维参考 | extra-aws-core | 642 | 云端操作需要 AWS CLI/SDK 和用户自己的 AWS 权限；不自动启动上游 uvx MCP 或 Claude hooks。 |
| Boltz 科研接口指南 | extra-boltz-api-cli | 43 | 实际远程计算需要 Boltz 客户端及服务凭证，可能产生计算费用；未请求提交任务时仅准备代码。 |
| iOS 应用开发参考 | extra-build-ios-apps | 76 | iOS 编译、签名和模拟器需要 macOS/Xcode；Windows 可以阅读与编写代码，不声称完成 iOS 构建。 |
| macOS 应用开发参考 | extra-build-macos-apps | 42 | 实际 macOS 构建、调试与公证需要 macOS/Xcode 及对应签名条件。 |
| Web 应用开发技能 | extra-build-web-apps | 138 | 按用户项目锁文件准备依赖；支付和后端服务使用用户自己的服务配置。 |
| Web 数据可视化参考 | extra-build-web-data-visualization | 164 | 交互页面运行需要其项目依赖；数据和可视化结果需要实际验证。 |
| CircleCI 流水线指南 | extra-circleci | 19 | 云端流水线读取或触发需要 CircleCI 服务权限，不依赖 ChatGPT 账号连接器。 |
| Cloudflare 开发参考 | extra-cloudflare | 366 | 部署和云资源操作需要 Wrangler/Cloudflare 认证；上游远端 MCP 不自动注册。 |
| CodeRabbit 审查接入指南 | extra-coderabbit | 7 | 实际外部审查需要 CodeRabbit CLI 或服务授权；未连接时可做本地代码审查但不能冒称外部结果。 |
| Falcon Foundry 开发参考 | extra-crowdstrike-falcon-foundry | 152 | 实际平台操作需要 CrowdStrike Falcon Foundry 账号/SDK 和相应权限。 |
| Falcon Fusion 工作流参考 | extra-crowdstrike-falcon-fusion | 180 | 实际部署、触发和查询需要 CrowdStrike Falcon Fusion 服务权限。 |
| Expo 应用开发技能 | extra-expo | 67 | 设备测试和发布还需 Android/iOS SDK、设备或用户自己的 Expo/EAS 服务。 |
| 网页游戏开发技能 | extra-game-studio | 40 | 游戏在项目实际浏览器/运行环境验证；生成媒体需要另外可用的工具或用户素材。 |
| Hyperframes 动画开发参考 | extra-hyperframes | 69 | 渲染或 CLI 操作需相应 npm 包和浏览器，不能把代码草稿当作已导出视频。 |
| Mixpanel 数据接口指南 | extra-mixpanel-headless | 20 | 真实项目查询需要用户的 Mixpanel 凭证，未配置时只准备请求与分析代码。 |
| 测序分析工作流参考 | extra-ngs-analysis | 81 | 执行需要对应生物信息工具、数据和计算环境；不自动下载数据或提交计算任务。 |
| NVIDIA 计算与推理参考 | extra-nvidia | 511 | GPU 计算需要对应硬件/CUDA；NIM 等远程接口需要用户自己的服务凭证。 |
| 插件评估与行为检查 | extra-plugin-eval | 72 | 不假设原环境的内部评测平台存在；可用本地脚本和实际 Codex 发现/工具调用核查。 |
| Qodo 测试与审查指南 | extra-qodo | 35 | 使用 Qodo 在线能力需用户自己的服务授权；没有该后端时不冒称完成 Qodo 审查。 |
| Remotion 视频开发参考 | extra-remotion | 260 | 导出需项目 Remotion 依赖、浏览器和用户素材；插件不自带视频生成服务。 |
| Sentry 排错接口指南 | extra-sentry | 10 | 读取组织、项目与事件需要用户自己的 Sentry 权限；没有凭证时可分析用户导出的资料。 |
| Superpowers 开发流程技能 | extra-superpowers | 73 | 不导入原平台 hooks，不强制创建分支、派生代理或重新索取已给出的授权。 |
| Temporal 工作流开发参考 | extra-temporal | 161 | 真实运行需要 Temporal 服务与项目 SDK；云端操作需用户自己的授权。 |
| Android 应用测试参考 | extra-test-android-apps | 14 | 实际设备测试需要 Android SDK 和设备/模拟器，不能仅凭测试脚本宣称通过。 |
| Twilio 通信开发参考 | extra-twilio-developer-kit | 115 | 真实短信、电话和外部通信需要 Twilio 凭证且可能收费，只在用户明确授权该操作时发送。 |
| Zotero 文献管理技能 | extra-zotero | 7 | 操作本机资料库需要 Zotero Desktop 和用户启用的本地 API；不自动重启或改配置。 |
| Vercel 开发与部署参考 | extra-vercel | 259 | 部署需 Vercel CLI 和用户自己的授权；原生 .app 连接器不注册。 |
| Supabase 数据库开发参考 | extra-supabase | 48 | 项目数据库和部署需要 Supabase CLI/SDK 及用户自己的凭证；原生 .app 连接器不注册。 |
| PostHog 产品分析参考 | extra-posthog | 12 | 真实项目查询需要用户自己的 PostHog 服务凭证；原生 .app 连接器不注册。 |
| 原生 Word 文档技能适配 | extra-native-documents | 83 | 处理本地 DOCX 时使用实际可用的文档工具、python-docx 或 OOXML；可用时使用 Codex workspace dependency loader。Google Docs 导入和原平台私有工具不作为必需步骤。参考原稿排版和渲染要求，无法渲染时说明。 |
| 原生 PDF 文件技能适配 | extra-native-pdf | 7 | 本地 PDF 处理可使用 pypdf、ReportLab、PyMuPDF 或 Poppler；先核对实际安装情况。没有原平台运行目录时使用用户项目环境，不引用容器绝对路径。 |
| 原生 PPT 文件技能适配 | extra-native-presentations | 65 | 按用户要求交付本地 PPTX 或 HTML；使用实际可用的演示 MCP、python-pptx 或 PptxGenJS。原稿默认 Spaces/Google Slides 的路线不适用于本适配版，不要求账号连接器。 |
| 原生表格文件技能适配 | extra-native-spreadsheets | 36 | 可用时使用 Codex workspace dependencies；否则选择已安装的表格 MCP、openpyxl 或项目工具。Google Sheets 导入和原生 artifact_session 不作为必需步骤；明确写入公式和实际重算结果的区别。 |
| Matt 工程技能补充 | extra-mattpocock-remainder | 164 | 已在编程开发上传的五个源技能目录不重复归档。本包保留其余工程、沟通及原包试验资料；试验资料不作为已稳定发布功能。只选择用户当前任务相关方法，不执行原平台初始化、自动分支或委派代理。 |

## 本次未收录

以下仅列名称和原因，不复制不适合本次 API 分发的源码；重复版本也不新增插件。详细清点数据见收录记录.json。

| 本机项目 | 类型/来源 | 原因 |
| --- | --- | --- |
| audio-voice-master | local | 核心功能依赖原平台媒体生成后端，本次没有可独立验证的 API 替代实现。 |
| gif-sticker-generator | local | 核心功能依赖原平台媒体生成后端，本次没有可独立验证的 API 替代实现。 |
| photo-id-generator | local | 核心功能依赖原平台媒体生成后端，本次没有可独立验证的 API 替代实现。 |
| story-video-generator | local | 核心功能依赖原平台媒体生成后端，本次没有可独立验证的 API 替代实现。 |
| atlassian-rovo | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| canva | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| chatcut | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| clickup | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| codex-security | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| consensus | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| datadog | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| dropbox | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| figma | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| github | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| granola | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| higgsfield | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| life-science-research | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| linear | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| magicpath | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| monday-com | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| notion | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| openai-ads-conversions | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| openai-developers | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| product-design | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| slack | openai-api-curated | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| stripe | openai-api-curated | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| browser | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| chrome | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| chrome | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| codex-app-tools | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| computer-use | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| latex | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| unified-computer-use | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| visualize | openai-bundled | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| app-695325bae7348191b58ae9349a963d22 | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| app-6a244fb509e481918985fee76373b0f9 | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| app-6a2baf2fad748191812393c3e00308ef | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| canva | openai-curated-remote | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| data-analytics | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| figma | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| github | openai-curated-remote | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| gmail | openai-curated-remote | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| heygen | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| notion | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| plugin-management | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| public-equity-investing | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| sharepoint | openai-curated-remote | 原包通过原生 .app/账号连接器提供能力，本次不作为 API 独立插件上传。 |
| visualize | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| work-pets | openai-curated-remote | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |
| template-creator | openai-primary-runtime | 内置/专有组件或缺少明确可分发许可，本次不复制源码。 |

## 安装与配置

根目录 install-all.cmd 会安装本市场新增条目，已安装客户的定时更新也会识别新增插件。单独添加市场仍然只显示列表。更新保留独立客户配置，不更改模型或 API 登录。

只把 skills/ 中的适配入口作为主动技能。source-archive/sources.zip 保留原稿的完整目录结构、字节及许可证，source-index.json 按主题索引，local-source-hashes.json 核对 ZIP 内每个原文件的 SHA256。第三方代码遵循自身许可证；新增入口采用本仓库 MIT，不替未声明许可的用户原稿重新许可。

## 原稿读取与 Windows 长路径

这批原稿采用 ZIP 存储，避免市场副本和 Codex 插件缓存路径较深时出现 Windows 长路径安装错误。ZIP 内条目保持原相对路径，未截断文件名或删去深层资源。

按需读取一个主题或参考文件：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "<插件目录>\scripts\read-source.ps1" -EntryPath "<source-index.json 中的 path>"
```

需要运行原稿中的代码时，先阅读代码及其依赖，再恢复到一个不存在的短目录：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "<插件目录>\scripts\read-source.ps1" -ExtractTo "C:\work\source-new"
```

读取器使用 Windows PowerShell 内置 ZIP 支持，不需要额外 Python 包。解压会预先检查所有路径，拒绝路径越界、已存在目标及超过 240 字符的输出路径，不自动执行任何原稿；若目标路径过长，应使用更短的新目录。客户自定义配置继续放在独立配置目录，原稿恢复目录仅用于参考与项目工作。
