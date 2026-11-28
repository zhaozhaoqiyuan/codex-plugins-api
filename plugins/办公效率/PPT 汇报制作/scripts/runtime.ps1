$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12

function Get-FileSha256([string]$Path){
 $stream=[IO.File]::OpenRead($Path);$algorithm=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-','').ToLowerInvariant()}finally{$stream.Dispose();$algorithm.Dispose()}
}
function Write-PluginLog([string]$Message) {
    $line=(Get-Date -Format o)+' '+$Message
    Add-Content -LiteralPath $script:PluginLog -Value $line -Encoding UTF8
}
function Get-PluginEnvironment([string]$PluginRoot) {
    if([Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() -ne 'X64') { throw 'This release supports Windows x64 only.' }
    $script:PluginBase=$env:CODEX_API_PLUGIN_CACHE
    if(-not $script:PluginBase){$script:PluginBase=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CodexApiPlugins'}
    $manifest=Get-Content -LiteralPath (Join-Path $PluginRoot '.codex-plugin/plugin.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $name=$manifest.name
    if($name -notmatch '^[a-z0-9-]+$'){throw 'Invalid plugin name'}
    $logDir=Join-Path $script:PluginBase ('logs\'+$name)
    [IO.Directory]::CreateDirectory($logDir)|Out-Null
    $script:PluginLog=Join-Path $logDir ((Get-Date -Format yyyy-MM-dd)+'.log')
    $env:PYTHONUTF8='1'
    $env:PYTHONNOUSERSITE='1'
    $configDir=Join-Path $script:PluginBase 'config'
    [IO.Directory]::CreateDirectory($configDir)|Out-Null
    $configFile=Join-Path $configDir ($name+'.json')
    if(-not(Test-Path -LiteralPath $configFile)){
        try { $s=[IO.File]::Open($configFile,[IO.FileMode]::CreateNew); $b=[Text.Encoding]::UTF8.GetBytes('{"allowedRoot":null}'); $s.Write($b,0,$b.Length); $s.Dispose() } catch [IO.IOException] { if(-not(Test-Path -LiteralPath $configFile)){throw} }
    }
    $settings=Get-Content -LiteralPath $configFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if($settings.allowedRoot){
        if(-not[IO.Path]::IsPathRooted($settings.allowedRoot) -or -not(Test-Path -LiteralPath $settings.allowedRoot -PathType Container)){throw 'allowedRoot must be an existing absolute directory.'}
        $env:CODEX_API_ALLOWED_ROOT=$settings.allowedRoot
        if($name -eq 'markitdown'){$env:MARKITDOWN_ROOT=$settings.allowedRoot}
    }
    $lock=Join-Path $PluginRoot 'requirements.lock.txt'
    $hash=(Get-FileSha256 $lock)
    $envRoot=Join-Path $script:PluginBase ('envs\'+$name+'\'+$hash.Substring(0,20))
    $python=Join-Path $envRoot 'Scripts\python.exe'
    $ready=Join-Path $envRoot '.ready'
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value.Replace('-','')
    $mutex=New-Object Threading.Mutex($false,('Local\CodexApiEnv-'+$identity+'-'+$name))
    $held=$false
    try {
        try{$held=$mutex.WaitOne(1800000)} catch [Threading.AbandonedMutexException]{$held=$true}
        if(-not $held){throw 'Timed out waiting for dependency preparation.'}
        if(-not(Test-Path -LiteralPath $ready) -or -not(Test-Path -LiteralPath $python)){
            Write-PluginLog ('Preparing '+$name+' version '+$manifest.version+' dependency lock '+$hash)
            $basePython=Find-CompatiblePython
            $previous=$ErrorActionPreference
            $ErrorActionPreference='Continue'
            & $basePython -m venv $envRoot 2>&1 | ForEach-Object { Add-Content -LiteralPath $script:PluginLog -Value ([string]$_) -Encoding UTF8 }
            $code=$LASTEXITCODE
            $ErrorActionPreference=$previous
            if($code -ne 0){throw 'Python virtual environment creation failed.'}
            $ErrorActionPreference='Continue'
            & $python -m pip install --disable-pip-version-check --only-binary=:all: --require-hashes --index-url https://pypi.org/simple -r $lock 2>&1 | ForEach-Object { Add-Content -LiteralPath $script:PluginLog -Value ([string]$_) -Encoding UTF8 }
            $code=$LASTEXITCODE
            $ErrorActionPreference=$previous
            if($code -ne 0){throw ('Dependency installation failed. See '+$script:PluginLog)}
            [IO.File]::WriteAllText($ready,$hash)
            Write-PluginLog 'Dependency installation completed.'
        }
    } finally {
        if($held){$mutex.ReleaseMutex()}
        $mutex.Dispose()
    }
    return $python
}
function Test-CompatiblePython([string]$Candidate){
    if(-not(Test-Path -LiteralPath $Candidate)){return $false}
    $old=$ErrorActionPreference; $ErrorActionPreference='Continue'
    & $Candidate -I -c 'import sys,struct,venv,ensurepip;sys.exit(0 if sys.version_info[:2]==(3,12) and sys.maxsize>2**32 else 1)' 2> ($script:PluginLog+'.probe.err')
    $code=$LASTEXITCODE; $ErrorActionPreference=$old
    return $code -eq 0
}
function Find-CompatiblePython {
    $candidates=@()
    foreach($key in @('HKCU:\Software\Python\PythonCore\3.12\InstallPath','HKLM:\Software\Python\PythonCore\3.12\InstallPath')){
        $item=Get-ItemProperty -LiteralPath $key -ErrorAction SilentlyContinue
        if($item -and $item.ExecutablePath){$candidates += $item.ExecutablePath}
    }
    $target=Join-Path $script:PluginBase 'runtime\python312'
    $candidates += (Join-Path $target 'python.exe')
    foreach($candidate in $candidates){if(Test-CompatiblePython $candidate){return $candidate}}
    $dir=Join-Path $script:PluginBase 'runtime'
    [IO.Directory]::CreateDirectory($dir)|Out-Null
    $installer=Join-Path $dir 'python-3.12.10-amd64.exe'
    $mutex=New-Object Threading.Mutex($false,'Local\CodexApiPython312')
    $held=$false
    try{
        try{$held=$mutex.WaitOne(1800000)} catch [Threading.AbandonedMutexException]{$held=$true}
        if(-not $held){throw 'Timed out waiting for Python runtime.'}
        if(Test-CompatiblePython (Join-Path $target 'python.exe')){return (Join-Path $target 'python.exe')}
        $download=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'python-runtime.json') -Raw | ConvertFrom-Json
        if(-not(Test-Path -LiteralPath $installer) -or (Get-FileSha256 $installer) -ne $download.sha256){
            Write-PluginLog 'Downloading official Python 3.12.10 x64 runtime.'
            $tmp=$installer+'.'+[Guid]::NewGuid().ToString('N')+'.download'
            try{
                Invoke-WebRequest -UseBasicParsing -Uri $download.url -OutFile $tmp -TimeoutSec 900
                if((Get-FileSha256 $tmp) -ne $download.sha256){throw 'Python installer SHA256 verification failed.'}
                Move-Item -LiteralPath $tmp -Destination $installer -Force
            }finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force}}
        }
        $signature=Get-AuthenticodeSignature -LiteralPath $installer
        if($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Python Software Foundation'){throw 'Official Python installer signature verification failed.'}
        $args=@('/quiet','InstallAllUsers=0',('TargetDir="'+$target+'"'),'PrependPath=0','Include_launcher=0','Include_pip=1','Include_tcltk=0','Include_test=0','Include_doc=0','Shortcuts=0',('/log "'+(Join-Path $dir 'python-install.log')+'"'))
        $proc=Start-Process -FilePath $installer -ArgumentList $args -WindowStyle Hidden -Wait -PassThru
        if($proc.ExitCode -notin @(0,3010)){throw ('Python installer failed: '+$proc.ExitCode)}
        $exe=Join-Path $target 'python.exe'
        if(-not(Test-CompatiblePython $exe)){throw 'Python runtime validation failed.'}
        Write-PluginLog 'Official Python runtime installed and validated.'
        return $exe
    }finally{if($held){$mutex.ReleaseMutex()};$mutex.Dispose()}
}
