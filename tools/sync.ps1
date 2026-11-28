param([ValidateSet('Install','Update','Check')][string]$Mode='Update',[string]$ClientRoot,[string]$Source,[string]$CodexHome,[switch]$NoSchedule)
$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue'
[Console]::InputEncoding=[Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$OutputEncoding=[Text.UTF8Encoding]::new($false)
if(-not $ClientRoot){$ClientRoot=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CodexApiMarket'}
[IO.Directory]::CreateDirectory($ClientRoot)|Out-Null
$logDir=Join-Path $ClientRoot 'logs';[IO.Directory]::CreateDirectory($logDir)|Out-Null
$runId=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)
$script:Log=Join-Path $logDir ($runId+'.log')
$settingsFile=Join-Path $ClientRoot 'settings.json';$stateFile=Join-Path $ClientRoot 'state.json'
$marketName='codex-plugins-api'
function Get-FileSha256([string]$Path){
 $stream=[IO.File]::OpenRead($Path);$algorithm=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-','').ToLowerInvariant()}finally{$stream.Dispose();$algorithm.Dispose()}
}
function Log([string]$Message,[string]$Level='INFO'){
 $line=(Get-Date -Format o)+' ['+$Level+'] '+$Message
 Add-Content -LiteralPath $script:Log -Value $line -Encoding UTF8;Write-Host $line
}
function Save-Json($Value,[string]$File){
 $tmp=$File+'.'+$runId+'.tmp'
 [IO.File]::WriteAllText($tmp,($Value|ConvertTo-Json -Depth 30),[Text.UTF8Encoding]::new($false))
 if(Test-Path -LiteralPath $File){[IO.File]::Replace($tmp,$File,[NullString]::Value)}else{[IO.File]::Move($tmp,$File)}
}
function Invoke-Codex([string[]]$Arguments){
 $attempts=1
 if($Arguments.Count -ge 3 -and $Arguments[1] -eq 'marketplace' -and $Arguments[2] -in @('add','upgrade')){$attempts=3}
 for($attempt=1;$attempt -le $attempts;$attempt++){
  Log ('codex '+($Arguments -join ' ')+'; attempt='+$attempt+'/'+$attempts)
  $errFile=Join-Path $logDir ($runId+'-native-'+$attempt+'.err')
  $old=$ErrorActionPreference;$ErrorActionPreference='Continue'
  $output=& $script:Codex @Arguments 2> $errFile;$code=$LASTEXITCODE;$ErrorActionPreference=$old
  foreach($line in @(Get-Content -LiteralPath $errFile -ErrorAction SilentlyContinue)){Log ([string]$line) 'CODEX'}
  Log ('exit='+$code)
  if($code -eq 0){return (($output -join [Environment]::NewLine)|ConvertFrom-Json)}
  if($attempt -lt $attempts){Log 'Marketplace command failed; retrying after a short delay.' 'WARN';Start-Sleep -Seconds (2*$attempt)}
 }
 throw ('Codex command failed after '+$attempts+' attempt(s), exit '+$code)
}
function Find-Codex {
 foreach($name in @('codex.cmd','codex.exe','codex')){
  $cmd=Get-Command $name -ErrorAction SilentlyContinue
  if($cmd -and $cmd.Source){return $cmd.Source}
 }
 $app=Get-AppxPackage -Name OpenAI.Codex -ErrorAction SilentlyContinue|Select-Object -First 1
 if($app){$candidate=Join-Path $app.InstallLocation 'app\resources\codex.exe';if(Test-Path -LiteralPath $candidate){return $candidate}}
 throw 'Codex CLI not found. Install/update Codex Desktop or the official Codex CLI, then run install-all.cmd again.'
}
function Use-WindowsProxy {
 if($env:HTTPS_PROXY -or $env:ALL_PROXY){return}
 $network=Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' -ErrorAction SilentlyContinue
 if(-not $network -or $network.ProxyEnable -ne 1 -or -not $network.ProxyServer){return}
 $proxy=[string]$network.ProxyServer
 if($proxy.Contains('=')){
  $https=@($proxy.Split(';')|Where-Object{$_ -match '^https='}|Select-Object -First 1)
  if(-not $https.Count){return};$proxy=$https[0].Substring(6)
 }
 if($proxy -notmatch '^https?://'){$proxy='http://'+$proxy}
 $uri=$null
 if([Uri]::TryCreate($proxy,[UriKind]::Absolute,[ref]$uri) -and $uri.Scheme -in @('http','https')){
  $env:HTTPS_PROXY=$proxy
  Log 'Using the current Windows proxy for this process; system proxy settings unchanged.'
 }
}
function Get-CodeHash([string]$Root){
 $items=Get-ChildItem -LiteralPath $Root -File -Recurse|Where-Object{$_.FullName -notmatch '[\\/](__pycache__|config)[\\/]' -and $_.Name -notmatch '(\.pyc$|^\.env$|\.local\.json$)'}|Sort-Object FullName
 $lines=@($items|ForEach-Object{($_.FullName.Substring($Root.Length).Replace('\','/'))+':'+(Get-FileSha256 $_.FullName)})
 $sha=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes(($lines -join [Environment]::NewLine))))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
}
function Register-UpdateTask {
 $taskName='Codex API Plugins '+$script:HomeId;$taskScript=Join-Path $ClientRoot 'sync.ps1'
 $argument='-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -File "'+$taskScript+'" -Mode Update -ClientRoot "'+$ClientRoot+'"'
 $action=New-ScheduledTaskAction -Execute (Join-Path $PSHOME 'powershell.exe') -Argument $argument
 $triggers=@((New-ScheduledTaskTrigger -AtLogOn -User ([Security.Principal.WindowsIdentity]::GetCurrent().Name)),(New-ScheduledTaskTrigger -Once -At (Get-Date).AddHours(1) -RepetitionInterval (New-TimeSpan -Hours 1)))
 $principal=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
 $options=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
 Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $triggers -Principal $principal -Settings $options -Description 'Update codex-plugins-api from GitHub; preserve user settings.' -Force|Out-Null
 Log ('Automatic updates registered: '+$taskName+'; logon and every hour.')
}
$mutex=$null;$held=$false
try {
 if(-not $CodexHome){if($env:CODEX_HOME){$CodexHome=$env:CODEX_HOME}else{$CodexHome=Join-Path ([Environment]::GetFolderPath('UserProfile')) '.codex'}}
 $settings=$null
 if(Test-Path -LiteralPath $settingsFile){$settings=Get-Content -LiteralPath $settingsFile -Raw -Encoding UTF8|ConvertFrom-Json}
 if($settings -and $Mode -ne 'Install'){$CodexHome=$settings.codexHome;if(-not $Source){$Source=$settings.source}}
 if(-not $Source){$Source='https://github.com/zhaozhaoqiyuan/codex-plugins-api.git'}
 Use-WindowsProxy
 $CodexHome=[IO.Path]::GetFullPath($CodexHome);$env:CODEX_HOME=$CodexHome;[IO.Directory]::CreateDirectory($CodexHome)|Out-Null
 $sha=[Security.Cryptography.SHA256]::Create();$script:HomeId=([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($CodexHome.ToLowerInvariant())))).Replace('-','').Substring(0,16);$sha.Dispose()
 $mutex=New-Object Threading.Mutex($false,('Local\CodexApiMarket-'+$script:HomeId))
 try{$held=$mutex.WaitOne(0)} catch [Threading.AbandonedMutexException]{$held=$true}
 if(-not $held){Log 'Another synchronization is running; skipped.';exit 0}
 $script:Codex=Find-Codex;Log ('Starting '+$Mode+'; source='+$Source+'; Codex home='+$CodexHome)
 $isLocal=Test-Path -LiteralPath $Source -PathType Container
 if($Mode -eq 'Install'){
  if($isLocal){$added=Invoke-Codex @('plugin','marketplace','add',$Source,'--json')}else{$added=Invoke-Codex @('plugin','marketplace','add',$Source,'--ref','main','--json')}
  if($added.marketplaceName -ne $marketName){throw 'Unexpected marketplace identity.'};$marketRoot=$added.installedRoot
 }else{
  if(-not $isLocal){$null=Invoke-Codex @('plugin','marketplace','upgrade',$marketName,'--json')}
  $markets=Invoke-Codex @('plugin','marketplace','list','--json')
  $entry=@($markets.marketplaces|Where-Object{$_.name -eq $marketName})
  if($entry.Count -ne 1){throw 'Marketplace missing. Run install-all.cmd to repair registration.'};$marketRoot=$entry[0].root
 }
 $catalog=Get-Content -LiteralPath (Join-Path $marketRoot '.agents\plugins\marketplace.json') -Raw -Encoding UTF8|ConvertFrom-Json
 if($catalog.name -ne $marketName -or @($catalog.plugins).Count -eq 0){throw 'Invalid or empty marketplace catalog.'}
 $listing=Invoke-Codex @('plugin','list','--marketplace',$marketName,'--available','--json')
 $oldState=@{}
 if(Test-Path -LiteralPath $stateFile){$saved=Get-Content -LiteralPath $stateFile -Raw -Encoding UTF8|ConvertFrom-Json;foreach($entry in $saved.plugins.PSObject.Properties){$oldState[$entry.Name]=$entry.Value}}
 $newState=@{};foreach($key in $oldState.Keys){$newState[$key]=$oldState[$key]}
 $failures=@();$seen=@{}
 foreach($plugin in $catalog.plugins){
  $name=[string]$plugin.name
  try {
   if($name -notmatch '^[a-z][a-z0-9-]{0,63}$' -or $seen.ContainsKey($name)){throw 'Invalid or duplicate plugin name.'};$seen[$name]=$true
   if($plugin.source.source -ne 'local'){throw 'Only self-contained local plugin sources supported.'}
   $candidate=[IO.Path]::GetFullPath((Join-Path $marketRoot $plugin.source.path));$allowed=[IO.Path]::GetFullPath($marketRoot).TrimEnd('\')+'\'
   if(-not $candidate.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)){throw 'Plugin path escapes marketplace root.'}
   $manifest=Get-Content -LiteralPath (Join-Path $candidate '.codex-plugin\plugin.json') -Raw -Encoding UTF8|ConvertFrom-Json
   if($manifest.name -ne $name -or $manifest.version -notmatch '^\d+\.\d+\.\d+$'){throw 'Plugin requires matching name and stable major.minor.patch version.'}
   $targetVersion=[version]$manifest.version;$installed=@($listing.installed|Where-Object{$_.name -eq $name});$hash=Get-CodeHash $candidate
   if($installed.Count -gt 0){
    $existing=$installed[0]
    if(-not $existing.enabled -and $Mode -ne 'Install'){Log ($name+' disabled by user; unchanged.');continue}
    if([version]$existing.version -gt $targetVersion){Log ($name+' downgrade blocked.');continue}
    if([version]$existing.version -eq $targetVersion){
     if($oldState.ContainsKey($name) -and $oldState[$name].codeHash -ne $hash){Log ($name+' code changed without a version increase; publish a higher version.') 'WARN'}
     $existingPath=Join-Path $CodexHome ('plugins/cache/'+$marketName+'/'+$name+'/'+$manifest.version)
     if(-not $newState.ContainsKey($name)){$newState[$name]=@{version=$manifest.version;installedPath=$existingPath;codeHash=$hash;updatedAt=(Get-Date -Format o)}}
     Log ($name+' already current: '+$manifest.version);continue
    }
   }
   Log ($name+' target='+$manifest.version+' codeHash='+$hash)
   if($Mode -eq 'Check'){Log ($name+' update available.');continue}
   $healthScript=Join-Path $candidate 'scripts\run.ps1';if(-not(Test-Path -LiteralPath $healthScript)){throw 'Missing dependency and health-check entry point.'}
   Log ($name+' preparing dependencies and checking candidate before installation.')
   $healthLog=Join-Path $logDir ($runId+'-'+$name+'-health.log')
   $healthArgs=@('-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',$healthScript,'--check')
   $old=$ErrorActionPreference;$ErrorActionPreference='Continue';$health=& powershell.exe @healthArgs 2> $healthLog;$code=$LASTEXITCODE;$ErrorActionPreference=$old
   if($code -ne 0){throw ($name+' candidate check failed; existing plugin retained. See '+$healthLog)}
   $healthResult=($health -join [Environment]::NewLine)|ConvertFrom-Json;if(-not $healthResult.ok){throw 'Candidate health check did not report success.'}
   $legacyBackup=Join-Path $ClientRoot ('preserved-config\'+$name+'\'+$runId)
   if($oldState.ContainsKey($name) -and $oldState[$name].installedPath){
    foreach($relative in @('config','.env','settings.local.json','config.local.json','.mcp.local.json')){
     $oldConfig=Join-Path $oldState[$name].installedPath $relative
     if(Test-Path -LiteralPath $oldConfig){[IO.Directory]::CreateDirectory($legacyBackup)|Out-Null;Copy-Item -LiteralPath $oldConfig -Destination (Join-Path $legacyBackup $relative) -Recurse -Force;Log ($name+' preserved local configuration '+$relative)}
    }
   }
   $result=Invoke-Codex @('plugin','add',($name+'@'+$marketName),'--json')
   if($result.version -ne $manifest.version){throw 'Installed plugin version does not match candidate.'}
   if(Test-Path -LiteralPath $legacyBackup){
    foreach($relative in @('config','.env','settings.local.json','config.local.json','.mcp.local.json')){
     $backup=Join-Path $legacyBackup $relative
     if(Test-Path -LiteralPath $backup){Copy-Item -LiteralPath $backup -Destination (Join-Path $result.installedPath $relative) -Recurse -Force}
    }
   }
   $newState[$name]=@{version=$result.version;installedPath=$result.installedPath;codeHash=$hash;updatedAt=(Get-Date -Format o)}
   Save-Json @{schemaVersion=1;plugins=$newState;checkedAt=(Get-Date -Format o)} $stateFile
   Log ($name+' installed successfully: '+$result.version)
  }catch{$failures += $name;Log ($name+': '+$_.Exception.Message) 'ERROR'}
 }
 if($Mode -ne 'Check'){Save-Json @{source=$Source;codexHome=$CodexHome;schemaVersion=1} $settingsFile;Save-Json @{schemaVersion=1;plugins=$newState;checkedAt=(Get-Date -Format o)} $stateFile}
 if($Mode -eq 'Install' -and -not $NoSchedule){if(-not(Test-Path -LiteralPath (Join-Path $ClientRoot 'sync.ps1'))){throw 'Persistent updater missing; run tools/install.ps1.'};Register-UpdateTask}
 if($failures.Count){throw ('Failed plugins: '+($failures -join ', ')+'. Successful plugins remain installed; retry to resume.')}
 Log 'Synchronization completed. New or restarted Codex sessions load updated plugins; running MCP processes keep their version until restarted.'
 exit 0
}catch{Log $_.Exception.Message 'ERROR';Log ('Failure at '+$_.ScriptStackTrace) 'ERROR';exit 1}
finally{if($held){$mutex.ReleaseMutex()};if($mutex){$mutex.Dispose()}}
