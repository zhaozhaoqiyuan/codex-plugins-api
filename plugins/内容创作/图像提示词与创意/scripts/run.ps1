param([switch]$check)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
foreach($name in @('design-image-prompt')){if(-not(Test-Path -LiteralPath (Join-Path $root ('skills/'+$name+'/SKILL.md')))){throw 'Missing skill'}}
Write-Output '{"ok":true,"plugin":"visual-prompt-design","skills":1}'
