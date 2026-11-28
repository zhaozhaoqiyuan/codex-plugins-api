---
name: maintain-csharp-legacy
description: 依据旧版 C# 和 .NET 项目目标修复代码，保留框架兼容性、配置与现有部署约束。
---

# 旧版 C# 项目维护

读取 csproj、sln、packages.config/锁文件和部署说明，核对 TargetFramework、工具链、语言版本、位数和依赖。不能把已安装的现代 dotnet SDK 当成可构建所有旧 .NET Framework 项目的证据。

修复遵循项目实际支持的语法和 API，关注资源释放、线程/UI 调度、编码、序列化、数据库与配置兼容。迁移建议与当前修复分开，除非用户已要求迁移，不升级目标框架或用新语法替换全部旧代码。

用实际可用的 MSBuild/Visual Studio/测试运行器检查相关目标。缺 targeting pack、旧 SDK、COM 或服务时列出具体缺口，区分静态审查与已成功构建。原稿保留于 source-archive，主动技能不要求下载来路不明的旧运行库。
