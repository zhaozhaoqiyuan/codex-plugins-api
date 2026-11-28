param([switch]$check)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
foreach($name in @('plan-content','write-edit-content')){if(-not(Test-Path -LiteralPath (Join-Path $root ('skills/'+$name+'/SKILL.md')))){throw 'Missing skill'}}
Write-Output '{"ok":true,"plugin":"content-writing","skills":2}'
