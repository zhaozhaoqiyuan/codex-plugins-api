# 批量安装与自动更新

普通客户双击根目录 install-all.cmd 即可。安装器会在 %LOCALAPPDATA%\CodexApiMarket 保存独立的更新器；删除下载的仓库文件夹不影响计划任务。

## 命令行

安装并开启每小时更新：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\install.ps1
```

仅安装，不建立计划任务：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\install.ps1 -NoSchedule
```

手动立即更新：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\CodexApiMarket\sync.ps1" -Mode Update
```

只检查版本，不安装（仍需联网刷新市场目录）：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\CodexApiMarket\sync.ps1" -Mode Check
```

查看或停用更新任务：

```powershell
Get-ScheduledTask -TaskName 'Codex API Plugins *'
Get-ScheduledTask -TaskName 'Codex API Plugins *' | Disable-ScheduledTask
```

停用任务只影响更新检查，保留插件和客户配置。重新运行安装入口可重新启用更新。

## 发布新版本

修改对应分类插件目录中的代码，提升 .codex-plugin/plugin.json 的 version（例如 1.0.0 → 1.0.1），验证后提交到 GitHub main。现有插件更新不需要修改市场清单；新增插件需要同步添加 .agents/plugins/marketplace.json 条目。

每个插件必须自包含 skills/、manifest 和 scripts/run.ps1 --check；使用 Python MCP 服务的插件还必须提供 requirements.lock.txt，纯技能插件不需要虚设 Python 依赖。--check 必须在必要资源缺失或不可运行时非零退出；通过检查不代表全部业务功能已经验证，发布前还需验证实际功能和 Codex 技能发现。

requirements.lock.txt 中记录用于 Windows x64 / CPython 3.12 的完整依赖版本和安装包 SHA256。更新依赖必须重新生成锁文件并验证，不能仅改掉哈希来绕过失败。

更新器本体固定在客户本地。需要升级更新器功能时，重新分发并执行 install-all.cmd；例行自动更新只管理市场目录和插件本体，不从网络执行任意新的安装器。

## 故障定位

先检查 %LOCALAPPDATA%\CodexApiMarket\logs 的本次日志，再检查 %LOCALAPPDATA%\CodexApiPlugins\logs\<插件名> 下的依赖安装/启动日志。网络失败不删除已有插件。首次安装失败时重新运行可从已完成项目继续。

若其他软件占用插件文件导致 Codex 缓存替换失败，关闭相应 Codex 会话后重试。任务状态异常时可手动执行上述更新命令查看错误。

开发测试可指定 -Source 本地目录、-ClientRoot、-CodexHome，并设置进程级 CODEX_API_PLUGIN_CACHE，将测试隔离到临时目录。它们不改变当前用户的系统环境变量。
