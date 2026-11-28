param([switch]$check)
$ErrorActionPreference="Stop"
$root=Split-Path -Parent $PSScriptRoot
$names=@("meeting-minutes","workplace-writing","weekly-report","work-planning")
foreach($name in $names){if(-not(Test-Path -LiteralPath (Join-Path $root ("skills/"+$name+"/SKILL.md")))){throw ("Missing skill: "+$name)}}
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Write-Output '{"ok":true,"plugin":"office-workflows","skills":4}'
