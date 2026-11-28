[CmdletBinding(DefaultParameterSetName='Search')]
param(
 [Parameter(Mandatory=$true,ParameterSetName='Search')][ValidateNotNullOrEmpty()][string]$Query,
 [Parameter(Mandatory=$true,ParameterSetName='Doi')][ValidateNotNullOrEmpty()][string]$Doi,
 [ValidateRange(1,20)][int]$Limit=5
)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$OutputEncoding=[Text.UTF8Encoding]::new($false)
$base=$env:CODEX_API_PLUGIN_CACHE
if(-not $base){$base=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CodexApiPlugins'}
$logDir=Join-Path $base 'logs\literature-search'
[IO.Directory]::CreateDirectory($logDir)|Out-Null
$logFile=Join-Path $logDir ((Get-Date -Format 'yyyy-MM-dd')+'.log')
function Write-QueryLog([string]$Message){
 Add-Content -LiteralPath $logFile -Encoding UTF8 -Value ((Get-Date -Format o)+' '+$Message)
}
function Plain-Text($Value){
 return [Net.WebUtility]::HtmlDecode(([string]$Value -replace '<[^>]+>','')).Trim()
}
function Convert-Record($Work){
 $year=$null
 foreach($field in @('published','published-print','published-online','issued')){
  $date=$Work.$field
  if($date -and $date.'date-parts' -and $date.'date-parts'[0].Count -gt 0){$year=$date.'date-parts'[0][0];break}
 }
 $authors=@()
 foreach($author in @($Work.author)){
  if(-not $author){continue}
  $label=(@($author.given,$author.family)|Where-Object{$_}) -join ' '
  if(-not $label){$label=[string]$author.name}
  if($label){$authors+=$label}
 }
 $title='';if(@($Work.title).Count -gt 0){$title=Plain-Text @($Work.title)[0]}
 $journal='';if(@($Work.'container-title').Count -gt 0){$journal=Plain-Text @($Work.'container-title')[0]}
 return [ordered]@{doi=[string]$Work.DOI;title=$title;authors=$authors;year=$year;journal=$journal;publisher=[string]$Work.publisher;type=[string]$Work.type;url=[string]$Work.URL}
}
try {
 if($PSCmdlet.ParameterSetName -eq 'Doi'){
  $Doi=($Doi.Trim() -replace '(?i)^https?://(dx\.)?doi\.org/','')
  if($Doi.Length -gt 512 -or $Doi -notmatch '^10\.\d{4,9}/\S+$'){throw 'Invalid DOI. Expected a value such as 10.1038/171737a0.'}
  $uri='https://api.crossref.org/works/'+[Uri]::EscapeDataString($Doi)
 }else{
  $Query=$Query.Trim()
  if(-not $Query -or $Query.Length -gt 1000){throw 'Query must contain between 1 and 1000 characters.'}
  $uri='https://api.crossref.org/works?rows='+$Limit+'&query.bibliographic='+[Uri]::EscapeDataString($Query)
 }
 $response=$null
 for($attempt=1;$attempt -le 3;$attempt++){
  Write-QueryLog ('Crossref '+$PSCmdlet.ParameterSetName+' request; attempt='+$attempt+'/3')
  try {
   $response=Invoke-RestMethod -Uri $uri -Method Get -TimeoutSec 20 -Headers @{'User-Agent'='CodexApiMarket/1.0 (literature-search)';'Accept'='application/json'}
   break
  }catch{
   $status=$null
   if($_.Exception.Response){$status=[int]$_.Exception.Response.StatusCode}
   Write-QueryLog ('Request failed; status='+$status+'; '+$_.Exception.Message)
   if($attempt -eq 3 -or ($status -and $status -ne 429 -and $status -lt 500)){throw}
   Start-Sleep -Seconds $attempt
  }
 }
 if(-not $response -or $response.status -ne 'ok' -or -not $response.message){throw 'Crossref returned an invalid response.'}
 $records=@()
 if($PSCmdlet.ParameterSetName -eq 'Doi'){
  $records+=Convert-Record $response.message
  if($records[0].doi -ine $Doi){throw 'Crossref DOI response did not match the requested DOI.'}
  $total=1
 }else{
  foreach($work in @($response.message.items)){
   if($work -and $work.DOI){$records+=Convert-Record $work}
  }
  $total=$response.message.'total-results'
 }
 Write-QueryLog ('Success; records='+$records.Count)
 [ordered]@{ok=$true;provider='Crossref';retrievedAt=(Get-Date).ToUniversalTime().ToString('o');mode=$PSCmdlet.ParameterSetName;total=$total;count=$records.Count;records=$records}|ConvertTo-Json -Depth 12
 exit 0
}catch{
 Write-QueryLog ('ERROR '+$_.Exception.Message)
 [ordered]@{ok=$false;provider='Crossref';error=$_.Exception.Message;log=$logFile}|ConvertTo-Json -Depth 4
 exit 1
}
