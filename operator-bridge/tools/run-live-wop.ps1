# General production frontend launcher. Reuses the accepted A7 dev harness unchanged.
[CmdletBinding()]
param(
  [string]$RepositoryRoot = "",
  [string]$OperatorBridgeUrl = "https://gokhan-lambda-vector.tailca6171.ts.net/",
  [string]$SchedulerHotkey = "Ctrl+Space"
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($RepositoryRoot)) {
  $RepositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}
$repo = (Resolve-Path $RepositoryRoot).Path
$dev = Join-Path $repo "operator-bridge\tools\workspace-operator-dev.ps1"
if (-not (Test-Path -LiteralPath $dev -PathType Leaf)) {
  throw "WOP_LIVE_DEV_SCRIPT_MISSING:$dev"
}

$sourceSha = (git -C $repo rev-parse HEAD).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $sourceSha -notmatch "^[0-9a-f]{40}$") {
  throw "WOP_LIVE_SOURCE_SHA_UNAVAILABLE"
}
$devBlob = (git -C $repo rev-parse ($sourceSha + ":operator-bridge/tools/workspace-operator-dev.ps1")).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $devBlob -ne "ac035d2fc898274c32cad43954ce44c15b198207") {
  throw "WOP_LIVE_FRONTEND_NOT_ACCEPTED_A7:$devBlob"
}

if (-not [Uri]::IsWellFormedUriString($OperatorBridgeUrl, [UriKind]::Absolute)) {
  throw "WOP_LIVE_OPERATOR_BRIDGE_URL_INVALID"
}
$uri = [Uri]$OperatorBridgeUrl
if ($uri.Scheme -ne "https") {
  throw "WOP_LIVE_OPERATOR_BRIDGE_URL_HTTPS_REQUIRED"
}
$statusUrl = $OperatorBridgeUrl.TrimEnd("/") + "/operator-bridge/v1/status"
try {
  $response = Invoke-WebRequest -UseBasicParsing -Uri $statusUrl -TimeoutSec 5
} catch {
  throw ("WOP_LIVE_BACKEND_UNAVAILABLE:" + $_.Exception.GetType().Name)
}
if ($response.StatusCode -ne 200) {
  throw ("WOP_LIVE_BACKEND_STATUS_HTTP_" + [int]$response.StatusCode)
}
try {
  $status = $response.Content | ConvertFrom-Json
} catch {
  throw "WOP_LIVE_BACKEND_STATUS_NOT_JSON"
}
if ($null -eq $status.readyManualCycles -or $null -eq $status.sentUnconfirmed) {
  throw "WOP_LIVE_BACKEND_STATUS_SHAPE_INVALID"
}

$engine = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
if (-not (Test-Path -LiteralPath $engine -PathType Leaf)) {
  throw "WOP_LIVE_POWERSHELL_ENGINE_MISSING:$engine"
}
& $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $dev stop -RepositoryRoot $repo
if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_PRESTOP_FAILED:$LASTEXITCODE" }
& $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $dev online -RepositoryRoot $repo -SchedulerHotkey $SchedulerHotkey -OperatorBridgeUrl $OperatorBridgeUrl
if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_FRONTEND_START_FAILED:$LASTEXITCODE" }

try {
  $post = Invoke-WebRequest -UseBasicParsing -Uri $statusUrl -TimeoutSec 5
  if ($post.StatusCode -ne 200) { throw "backend status not 200" }
} catch {
  & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $dev stop -RepositoryRoot $repo | Out-Null
  throw ("WOP_LIVE_BACKEND_LOST_AFTER_FRONTEND_START:" + $_.Exception.GetType().Name)
}

Write-Host ("WOP_LIVE_SOURCE_SHA=" + $sourceSha)
Write-Host ("WOP_LIVE_FRONTEND_DEV_BLOB=" + $devBlob)
Write-Host ("WOP_LIVE_STATUS_URL=" + $statusUrl)
Write-Host "WOP_LIVE_ONLINE=PASS"
