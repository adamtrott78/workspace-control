# General production frontend launcher. Uses the physically accepted Nov-26 Operator successor plus the reviewed exact-SHA live-path launcher adaptation.
[CmdletBinding()]
param(
  [Parameter(Mandatory=$true)]
  [ValidatePattern("^[0-9a-fA-F]{40}$")]
  [string]$ExpectedSha,
  [string]$RepositoryRoot = "",
  [string]$OperatorBridgeUrl = "https://gokhan-lambda-vector.tailca6171.ts.net/",
  [string]$SchedulerHotkey = "Ctrl+Space",
  [switch]$VerifySourceOnly
)

$ErrorActionPreference = "Stop"

if (-not $PSBoundParameters.ContainsKey("OperatorBridgeUrl") -and
    -not [string]::IsNullOrWhiteSpace($env:WORKSPACE_OPERATOR_BRIDGE_URL)) {
  $OperatorBridgeUrl = $env:WORKSPACE_OPERATOR_BRIDGE_URL
}

if ([string]::IsNullOrWhiteSpace($RepositoryRoot)) {
  throw "WOP_LIVE_REPOSITORY_ROOT_REQUIRED"
}
$repo = (Resolve-Path $RepositoryRoot).Path
$expectedSha = $ExpectedSha.ToLowerInvariant()

$liveRoot = [System.IO.Path]::GetFullPath((Join-Path $env:LOCALAPPDATA "WorkspaceControl\OperatorBridge\LiveExecutions")).TrimEnd("\")
$repoFull = [System.IO.Path]::GetFullPath($repo).TrimEnd("\")
$livePrefix = $liveRoot + "\"
if (-not $repoFull.StartsWith($livePrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "WOP_LIVE_EXECUTION_ROOT_OUTSIDE_CONTROLLED_ROOT:$repoFull"
}
$leaf = Split-Path -Leaf $repoFull
if (-not $leaf.StartsWith(("exec-" + $expectedSha + "-"), [System.StringComparison]::OrdinalIgnoreCase)) {
  throw "WOP_LIVE_EXECUTION_ROOT_NAME_MISMATCH:$leaf"
}
if (-not (Test-Path -LiteralPath (Join-Path $repo ".git") -PathType Container)) {
  throw "WOP_LIVE_STANDALONE_GIT_METADATA_REQUIRED"
}

$sourceSha = (git -C $repo rev-parse HEAD).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $sourceSha -ne $expectedSha) {
  throw "WOP_LIVE_SOURCE_SHA_MISMATCH:$sourceSha"
}

$hooksPath = (git -C $repo config --local --get core.hooksPath).Trim()
if ($LASTEXITCODE -ne 0 -or $hooksPath -ne "NUL") {
  throw "WOP_LIVE_HOOKS_POLICY_MISMATCH:$hooksPath"
}
$autoCrlf = (git -C $repo config --local --get core.autocrlf).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $autoCrlf -ne "false") {
  throw "WOP_LIVE_AUTOCRLF_POLICY_MISMATCH:$autoCrlf"
}
$longPaths = (git -C $repo config --local --get core.longpaths).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $longPaths -ne "true") {
  throw "WOP_LIVE_LONGPATHS_POLICY_MISMATCH:$longPaths"
}

$dev = Join-Path $repo "operator-bridge\tools\workspace-operator-dev.ps1"
if (-not (Test-Path -LiteralPath $dev -PathType Leaf)) {
  throw "WOP_LIVE_DEV_SCRIPT_MISSING:$dev"
}

$helper = Join-Path $repo "operator-bridge\src\WorkspaceOperator\bin\Release\net10.0-windows\WorkspaceOperator.exe"
if (Test-Path -LiteralPath $helper -PathType Leaf) {
  throw "WOP_LIVE_PREEXISTING_HELPER_OUTPUT:$helper"
}

$dirty = @(git -C $repo status --porcelain=v1 --untracked-files=all --ignored)
if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_EXECUTION_WORKTREE_STATUS_FAILED" }
if ($dirty.Count -ne 0) {
  throw ("WOP_LIVE_EXECUTION_WORKTREE_DIRTY:" + ($dirty -join "|"))
}
git -C $repo diff --no-ext-diff --quiet $expectedSha -- .
if ($LASTEXITCODE -ne 0) {
  throw "WOP_LIVE_TRACKED_EXECUTION_INPUT_MISMATCH"
}

function Assert-ExactWorkingTreeBlob(
  [string]$RelativePath,
  [string]$AbsolutePath,
  [string]$MismatchCode
) {
  $expected = (git -C $repo rev-parse ($expectedSha + ":" + $RelativePath)).Trim().ToLowerInvariant()
  if ($LASTEXITCODE -ne 0 -or $expected -notmatch "^[0-9a-f]{40}$") {
    throw ("WOP_LIVE_EXPECTED_BLOB_UNAVAILABLE:" + $RelativePath)
  }
  $actual = (git -C $repo hash-object ("--path=" + $RelativePath) -- $AbsolutePath).Trim().ToLowerInvariant()
  if ($LASTEXITCODE -ne 0 -or $actual -notmatch "^[0-9a-f]{40}$") {
    throw ("WOP_LIVE_WORKTREE_BLOB_UNAVAILABLE:" + $RelativePath)
  }
  if ($actual -ne $expected) {
    throw ($MismatchCode + ":expected=" + $expected + ":actual=" + $actual)
  }
  return $actual
}

$liveRelative = "operator-bridge/tools/run-live-wop.ps1"
$livePath = (Resolve-Path $MyInvocation.MyCommand.Path).Path
$liveBlob = Assert-ExactWorkingTreeBlob $liveRelative $livePath "WOP_LIVE_WRAPPER_WORKTREE_MISMATCH"

$devRelative = "operator-bridge/tools/workspace-operator-dev.ps1"
$devBlob = Assert-ExactWorkingTreeBlob $devRelative $dev "WOP_LIVE_FRONTEND_WORKTREE_MISMATCH"
if ($devBlob -ne "c3b8213a83e36da760ec8bec839081af4246f384") {
  throw "WOP_LIVE_FRONTEND_NOT_ACCEPTED_SUCCESSOR:$devBlob"
}

$webExtCache = Join-Path $env:LOCALAPPDATA "WorkspaceControl\OperatorBridge\Stage12\web-ext-10.8.0"
if (Test-Path -LiteralPath $webExtCache) {
  Remove-Item -LiteralPath $webExtCache -Recurse -Force -ErrorAction Stop
}
Write-Host "WOP_LIVE_MUTABLE_TOOL_CACHE_CLEARED=PASS"

if ($VerifySourceOnly) {
  Write-Host ("WOP_LIVE_EXECUTION_ROOT=" + $repoFull)
  Write-Host ("WOP_LIVE_SOURCE_SHA=" + $sourceSha)
  Write-Host ("WOP_LIVE_WRAPPER_BLOB=" + $liveBlob)
  Write-Host ("WOP_LIVE_FRONTEND_DEV_BLOB=" + $devBlob)
  Write-Host "WOP_LIVE_ISOLATED_SOURCE_VERIFICATION=PASS"
  return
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
Write-Host ("WOP_LIVE_WRAPPER_BLOB=" + $liveBlob)
Write-Host ("WOP_LIVE_FRONTEND_DEV_BLOB=" + $devBlob)
Write-Host ("WOP_LIVE_STATUS_URL=" + $statusUrl)
Write-Host "WOP_LIVE_ONLINE=PASS"
