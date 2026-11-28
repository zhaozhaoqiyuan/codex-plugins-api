param([switch]$check)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$names=@("study-plan","practice-quiz")
foreach($name in $names){if(-not(Test-Path -LiteralPath (Join-Path $root ('skills/'+$name+'/SKILL.md')))){throw ('Missing skill: '+$name)}}
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Write-Output '{"ok":true,"plugin":"study-planner","skills":2}'
