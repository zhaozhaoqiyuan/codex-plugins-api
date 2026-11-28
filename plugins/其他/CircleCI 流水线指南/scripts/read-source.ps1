param([string]$EntryPath,[string]$ExtractTo)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root=Split-Path -Parent $PSScriptRoot
$zipPath=Join-Path $root 'source-archive/sources.zip'
if([bool]$EntryPath -eq [bool]$ExtractTo){throw 'Specify exactly one of -EntryPath or -ExtractTo.'}
$zip=[IO.Compression.ZipFile]::OpenRead($zipPath)
try {
 if($EntryPath){
  $name=$EntryPath.Replace('\','/')
  $entry=$zip.GetEntry($name)
  if(-not $entry){throw ('Source entry not found: '+$name)}
  if($entry.Length -gt 8388608){throw 'Entry too large for text reading. Extract it instead.'}
  $stream=$entry.Open()
  $reader=New-Object IO.StreamReader($stream,[Text.UTF8Encoding]::new($false,$true),$true)
  try{[Console]::Write($reader.ReadToEnd())}finally{$reader.Dispose();$stream.Dispose()}
 }else{
  $destination=[IO.Path]::GetFullPath($ExtractTo).TrimEnd('\')
  if(Test-Path -LiteralPath $destination){throw 'Extraction destination must not exist. Choose a new short directory.'}
  $prefix=$destination+'\'
  $targets=@{}
  foreach($entry in $zip.Entries){
   $name=$entry.FullName
   if($name -match '(^[/\\]|^[a-zA-Z]:|[\\:]|(^|/)\.\.(/|$))'){throw 'Unsafe archive entry.'}
   $target=[IO.Path]::GetFullPath((Join-Path $destination $name))
   if(-not $target.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Archive entry escapes destination.'}
   if($target.Length -gt 240){throw 'Output path exceeds 240 characters. Choose a shorter extraction directory.'}
   if($targets.ContainsKey($target)){throw 'Duplicate archive path.'}
   $targets[$target]=$true
  }
  # All paths are checked before any directory is created. Nothing is executed.
  [IO.Directory]::CreateDirectory($destination)|Out-Null
  foreach($entry in $zip.Entries){
   $target=[IO.Path]::GetFullPath((Join-Path $destination $entry.FullName))
   [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))|Out-Null
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$target,$false)
  }
  [Console]::WriteLine($destination)
 }
}finally{$zip.Dispose()}
