param([switch]$check)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
foreach($name in @('diagnose-bug','implement-feature')){if(-not(Test-Path -LiteralPath (Join-Path $root ('skills/'+$name+'/SKILL.md')))){throw 'Missing skill'}}
Write-Output '{"ok":true,"plugin":"coding-workbench","skills":2}'
