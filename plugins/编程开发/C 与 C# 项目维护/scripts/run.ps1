param([switch]$check)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
foreach($name in @('maintain-c-project','maintain-csharp-legacy')){if(-not(Test-Path -LiteralPath (Join-Path $root ('skills/'+$name+'/SKILL.md')))){throw 'Missing skill'}}
Write-Output '{"ok":true,"plugin":"legacy-language-workbench","skills":2}'
