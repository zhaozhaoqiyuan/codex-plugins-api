# 编程开发

本分类发布 4 个 Codex 插件、8 个主动技能。均为技能型插件，启动时没有额外 MCP 进程、付费服务或账号连接器依赖，使用客户既有的 Codex API 模型。

| 中文目录 / 显示名称 | 插件 ID | 主动技能 | 本机来源 |
| --- | --- | --- | --- |
| 代码开发与问题排查 | coding-workbench | 功能开发与验证、问题复现与修复 | ai-coder、code-expert；已安装 Matt Pocock diagnosing-bugs、tdd |
| 代码审查与重构 | code-review-refactor | 变更审查、模块重构 | 已安装 Matt Pocock code-review、codebase-design |
| C 与 C# 项目维护 | legacy-language-workbench | C 项目维护、旧 C# 项目维护 | c-senior-engineer、csharp-legacy-expert |
| 需求分析与交互原型 | requirements-prototype | 产品需求、交互原型 | prd-to-prototype、frontend-design-master；已安装 Matt Pocock prototype |

GitHub mattpocock/skills 的诊断、双轴审查、模块设计和原型方法实际用于入口改写，并保留原文和 MIT 许可证。中文本机插件来自 vinvcn/mattpocock-skills-zh-CN，缓存提交与归档来源一致。用户本机及插件原稿共 23 个文件，逐项 SHA256 可核对，均在 source-archive/ 中，不参与主动发现。

添加市场可浏览；批量安装与自动更新运行根 install-all.cmd。仅 skills/ 中八个适配入口启用，不要求原平台 tracker、子代理或其他技能先初始化。修复/审查按客户实际仓库、工具链和授权执行，不更改 API 供应商或登录方式。

插件能加载不代表所有客户项目都有编译环境。C/C#、前端和后端项目可能需要其 SDK、包管理器、数据库等，技能会按实际可用环境执行并说明缺口。没有实际构建、测试或浏览器检查时，不声称已经通过；本分类的验收验证了打包、安装、技能发现及原稿一致性，没有对客户模型执行付费推理。

来源与许可证见各包 SOURCES.md、LOCAL-SOURCES.md；结果见[验证记录](验证记录.md)。
