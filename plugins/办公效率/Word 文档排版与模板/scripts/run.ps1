param([Parameter(ValueFromRemainingArguments=$true)][string[]]$ToolArgs)
try {
    . (Join-Path $PSScriptRoot 'runtime.ps1')
    $root=Split-Path -Parent $PSScriptRoot
    $python=Get-PluginEnvironment $root
    $entry=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'entrypoint.txt') -Raw
    $entry=$entry.Trim()
    if(-not $ToolArgs -or $ToolArgs.Count -eq 0){$ToolArgs=@('--stdio')}
    Write-PluginLog ('Starting plugin; mode '+$ToolArgs[0])
    [Console]::InputEncoding=[Text.UTF8Encoding]::new($false)
    [Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
    $OutputEncoding=[Text.UTF8Encoding]::new($false)
    $ErrorActionPreference='Continue'
    & $python (Join-Path $root $entry) @ToolArgs 2> ($script:PluginLog+'.'+$PID+'.stderr')
    $code=$LASTEXITCODE
    if($code -ne 0){Write-PluginLog ('Plugin process failed; exit '+$code)}
    exit $code
} catch {
    if($script:PluginLog){Write-PluginLog ('Startup error: '+$_.Exception.Message)}
    [Console]::Error.WriteLine('Plugin startup failed: '+$_.Exception.Message)
    exit 1
}
