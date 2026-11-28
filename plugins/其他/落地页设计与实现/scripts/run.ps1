param([switch]$check)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
foreach($name in @('use-landing-page-generator')){if(-not(Test-Path -LiteralPath (Join-Path $root ('skills/'+$name+'/SKILL.md')))){throw 'Missing skill'}}
if(-not(Test-Path -LiteralPath (Join-Path $root 'source-archive/sources.zip'))){throw 'Missing source archive'}
Write-Output '{"ok":true,"plugin":"extra-landing-page-generator","skills":1}'
