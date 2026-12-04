[CmdletBinding()]
param(
  [string]$RepositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
)

$ErrorActionPreference = "Stop"
$sourceRoot = [System.IO.Path]::GetFullPath($RepositoryRoot)
$tempRoot = if (-not [string]::IsNullOrWhiteSpace($env:RUNNER_TEMP)) {
  $env:RUNNER_TEMP
} elseif (-not [string]::IsNullOrWhiteSpace($env:TEMP)) {
  $env:TEMP
} else {
  [System.IO.Path]::GetTempPath()
}
$sha = (git -C $sourceRoot rev-parse HEAD).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $sha -notmatch "^[0-9a-f]{40}$") { throw "PRODUCTION_REGRESSION_SOURCE_SHA_UNAVAILABLE" }

$fixtureLocal = Join-Path $tempRoot ("wop-live-production-" + [guid]::NewGuid().ToString("N"))
$env:LOCALAPPDATA = $fixtureLocal
$commandDirectory = Join-Path $fixtureLocal "Microsoft\WindowsApps"
New-Item -ItemType Directory -Path $commandDirectory -Force | Out-Null
$env:PATH = $commandDirectory + ";" + $env:PATH

$beforeFirefox = @(Get-Process firefox -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id | Sort-Object)
$beforeOperator = @(Get-Process WorkspaceOperator -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id | Sort-Object)

$devCheckout = Join-Path $fixtureLocal "WorkspaceControl\OperatorBridge\DevCheckout"
git clone --no-local $sourceRoot $devCheckout
if ($LASTEXITCODE -ne 0) { throw "PRODUCTION_REGRESSION_DEV_CLONE_FAILED" }
$productionOrigin = (git -C $sourceRoot remote get-url origin).Trim()
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($productionOrigin)) {
  throw "PRODUCTION_REGRESSION_SOURCE_ORIGIN_UNAVAILABLE"
}
git -C $devCheckout remote set-url origin $productionOrigin
if ($LASTEXITCODE -ne 0) { throw "PRODUCTION_REGRESSION_DEV_ORIGIN_BIND_FAILED" }

$devFrontend = Join-Path $devCheckout "operator-bridge\tools\workspace-operator-dev.ps1"
Add-Content -LiteralPath $devFrontend -Value "# deliberate-dirty-successor-source"
$exclude = Join-Path $devCheckout ".git\info\exclude"
Add-Content -LiteralPath $exclude -Value "/operator-bridge/src/FirefoxAdapter/ignored-probe.js"
Add-Content -LiteralPath $exclude -Value "/operator-bridge/src/WorkspaceOperator/bin/Release/net10.0-windows/WorkspaceOperator.exe"

$dirtyFrontend = Join-Path $devCheckout "operator-bridge\src\FirefoxAdapter\ignored-probe.js"
Set-Content -LiteralPath $dirtyFrontend -Value "dirty-extension-input" -Encoding ASCII
$dirtyHelper = Join-Path $devCheckout "operator-bridge\src\WorkspaceOperator\bin\Release\net10.0-windows\WorkspaceOperator.exe"
New-Item -ItemType Directory -Path (Split-Path -Parent $dirtyHelper) -Force | Out-Null
Set-Content -LiteralPath $dirtyHelper -Value "dirty-helper" -Encoding ASCII
git -C $devCheckout check-ignore -q "operator-bridge/src/FirefoxAdapter/ignored-probe.js"
if ($LASTEXITCODE -ne 0) { throw "PRODUCTION_REGRESSION_FRONTEND_NOT_IGNORED" }
git -C $devCheckout check-ignore -q "operator-bridge/src/WorkspaceOperator/bin/Release/net10.0-windows/WorkspaceOperator.exe"
if ($LASTEXITCODE -ne 0) { throw "PRODUCTION_REGRESSION_HELPER_NOT_IGNORED" }

$cache = Join-Path $fixtureLocal "WorkspaceControl\OperatorBridge\Stage12\web-ext-10.8.0"
New-Item -ItemType Directory -Path $cache -Force | Out-Null
Set-Content -LiteralPath (Join-Path $cache "dirty-cache-sentinel.txt") -Value "dirty-cache" -Encoding ASCII

$engine = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$installer = Join-Path $sourceRoot "operator-bridge\tools\install-wop-commands.ps1"
& $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $installer
if ($LASTEXITCODE -ne 0) { throw "PRODUCTION_REGRESSION_INSTALL_FAILED" }

$shim = Join-Path $commandDirectory "wop-live.cmd"
$shimOut = Join-Path $tempRoot ("wop-live-shim-" + [guid]::NewGuid().ToString("N") + ".out")
$shimErr = Join-Path $tempRoot ("wop-live-shim-" + [guid]::NewGuid().ToString("N") + ".err")
$shimArgs = @("/d","/c",("`"" + $shim + "`""),$sha,"-VerifySourceOnly")
$shimProcess = Start-Process -FilePath $env:ComSpec -ArgumentList $shimArgs -Wait -PassThru -NoNewWindow -RedirectStandardOutput $shimOut -RedirectStandardError $shimErr
$joined = ((Get-Content $shimOut -Raw -ErrorAction SilentlyContinue) + "`n" + (Get-Content $shimErr -Raw -ErrorAction SilentlyContinue))
Remove-Item $shimOut,$shimErr -Force -ErrorAction SilentlyContinue
if ($shimProcess.ExitCode -ne 0) { throw ("PRODUCTION_REGRESSION_WOP_LIVE_FAILED:" + $joined) }
if ($joined -notmatch "WOP_LIVE_ISOLATED_SOURCE_VERIFICATION=PASS") {
  throw ("PRODUCTION_REGRESSION_VERIFY_MARKER_MISSING:" + $joined)
}
$match = [regex]::Match($joined, "WOP_LIVE_EXECUTION_ROOT=([^\r\n]+)")
if (-not $match.Success) { throw ("PRODUCTION_REGRESSION_ROOT_MISSING:" + $joined) }
$execRoot = $match.Groups[1].Value.Trim()

$controlledRoot = [System.IO.Path]::GetFullPath((Join-Path $fixtureLocal "WorkspaceControl\OperatorBridge\LiveExecutions")).TrimEnd("\") + "\"
if (-not ([System.IO.Path]::GetFullPath($execRoot).StartsWith($controlledRoot, [System.StringComparison]::OrdinalIgnoreCase))) {
  throw "PRODUCTION_REGRESSION_ROOT_OUTSIDE_CONTROL"
}
if ((git -C $execRoot rev-parse HEAD).Trim().ToLowerInvariant() -ne $sha) { throw "PRODUCTION_REGRESSION_EXEC_SHA_MISMATCH" }
$execDirty = @(git -C $execRoot status --porcelain=v1 --untracked-files=all --ignored)
if ($execDirty.Count -ne 0) { throw ("PRODUCTION_REGRESSION_EXEC_DIRTY:" + ($execDirty -join "|")) }

$execFrontend = Join-Path $execRoot "operator-bridge\tools\workspace-operator-dev.ps1"
$execFrontendBlob = (git -C $execRoot hash-object --path=operator-bridge/tools/workspace-operator-dev.ps1 -- $execFrontend).Trim().ToLowerInvariant()
if ($execFrontendBlob -ne "64edc1e446d185a969c3dc055cadbd77acc79613") { throw ("PRODUCTION_REGRESSION_FRONTEND_BLOB_MISMATCH:" + $execFrontendBlob) }
if (Test-Path -LiteralPath (Join-Path $execRoot "operator-bridge\src\FirefoxAdapter\ignored-probe.js")) { throw "PRODUCTION_REGRESSION_DIRTY_FRONTEND_COPIED" }
if (Test-Path -LiteralPath (Join-Path $execRoot "operator-bridge\src\WorkspaceOperator\bin\Release\net10.0-windows\WorkspaceOperator.exe")) { throw "PRODUCTION_REGRESSION_DIRTY_HELPER_COPIED" }
if (Test-Path -LiteralPath $cache) { throw "PRODUCTION_REGRESSION_MUTABLE_CACHE_NOT_CLEARED" }

# Regression: native npm output inside Ensure-WebExt must never become part of
# the PowerShell function return value. A noisy npm process previously caused
# $webExt to become a multi-item value and Split-Path failed during live start.
$noiseRoot = Join-Path $tempRoot ("wop-webext-return-" + [guid]::NewGuid().ToString("N"))
$noiseNode = Join-Path $noiseRoot "node"
$noiseLocal = Join-Path $noiseRoot "local"
$noiseProbe = Join-Path $noiseRoot "probe.ps1"
New-Item -ItemType Directory -Path $noiseNode -Force | Out-Null
@'
@echo NOISY_NPM_STDOUT
@echo NOISY_NPM_STDERR 1>&2
@mkdir node_modules\.bin
@mkdir node_modules\web-ext
@echo @echo off>node_modules\.bin\web-ext.cmd
@echo {"version":"10.8.0"}>node_modules\web-ext\package.json
@exit /b 0
'@ | Set-Content -LiteralPath (Join-Path $noiseNode "npm.cmd") -Encoding ASCII

@'
param(
  [Parameter(Mandatory=$true)][string]$DevScript,
  [Parameter(Mandatory=$true)][string]$RepoRoot,
  [Parameter(Mandatory=$true)][string]$NodeDir,
  [Parameter(Mandatory=$true)][string]$LocalRoot
)
$ErrorActionPreference = "Stop"
$env:LOCALAPPDATA = $LocalRoot
. $DevScript -Action status -RepositoryRoot $RepoRoot
$result = @(Ensure-WebExt $NodeDir)
if ($result.Count -ne 1) {
  throw ("NOISY_NPM_RETURN_COUNT:" + $result.Count + ":" + ($result -join "|"))
}
$expected = Join-Path $LocalRoot "WorkspaceControl\OperatorBridge\Stage12\web-ext-10.8.0\node_modules\.bin\web-ext.cmd"
if ([string]$result[0] -ne $expected) {
  throw ("NOISY_NPM_RETURN_PATH:" + [string]$result[0])
}
Write-Host "PRODUCTION_WEB_EXT_NOISY_NPM_RETURN=PASS"
'@ | Set-Content -LiteralPath $noiseProbe -Encoding UTF8

$devSource = Join-Path $sourceRoot "operator-bridge\tools\workspace-operator-dev.ps1"
$noiseOut = Join-Path $noiseRoot "probe.out"
$noiseErr = Join-Path $noiseRoot "probe.err"
$noiseArgs = @(
  "-NoLogo","-NoProfile","-ExecutionPolicy","Bypass",
  "-File",$noiseProbe,
  "-DevScript",$devSource,
  "-RepoRoot",$sourceRoot,
  "-NodeDir",$noiseNode,
  "-LocalRoot",$noiseLocal
)
$noiseProcess = Start-Process -FilePath $engine -ArgumentList $noiseArgs -Wait -PassThru -NoNewWindow -RedirectStandardOutput $noiseOut -RedirectStandardError $noiseErr
$noiseText = ((Get-Content $noiseOut -Raw -ErrorAction SilentlyContinue) + "`n" + (Get-Content $noiseErr -Raw -ErrorAction SilentlyContinue))
if ($noiseProcess.ExitCode -ne 0) {
  throw ("PRODUCTION_WEB_EXT_NOISY_NPM_RETURN_FAILED:" + $noiseText)
}
if ($noiseText -notmatch "PRODUCTION_WEB_EXT_NOISY_NPM_RETURN=PASS") {
  throw ("PRODUCTION_WEB_EXT_NOISY_NPM_RETURN_MARKER_MISSING:" + $noiseText)
}
Remove-Item -LiteralPath $noiseRoot -Recurse -Force -ErrorAction SilentlyContinue

function Assert-WrapperFailure([string]$Root, [string]$Code) {
  $stdout = Join-Path $tempRoot ("wrapper-" + [guid]::NewGuid().ToString("N") + ".out")
  $stderr = Join-Path $tempRoot ("wrapper-" + [guid]::NewGuid().ToString("N") + ".err")
  try {
    $wrapper = Join-Path $execRoot "operator-bridge\tools\run-live-wop.ps1"
    $args = @("-NoLogo","-NoProfile","-ExecutionPolicy","Bypass","-File",$wrapper,"-RepositoryRoot",$Root,"-ExpectedSha",$sha,"-VerifySourceOnly")
    $p = Start-Process -FilePath $engine -ArgumentList $args -Wait -PassThru -NoNewWindow -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $text = ((Get-Content $stdout -Raw -ErrorAction SilentlyContinue) + "`n" + (Get-Content $stderr -Raw -ErrorAction SilentlyContinue))
    if ($p.ExitCode -eq 0) { throw ("PRODUCTION_REGRESSION_EXPECTED_FAILURE_MISSING:" + $Code) }
    if ($text -notmatch [regex]::Escape($Code)) { throw ("PRODUCTION_REGRESSION_WRONG_FAILURE:" + $Code + ":" + $text) }
  } finally {
    Remove-Item $stdout,$stderr -Force -ErrorAction SilentlyContinue
  }
}

Assert-WrapperFailure $sourceRoot "WOP_LIVE_EXECUTION_ROOT_OUTSIDE_CONTROLLED_ROOT"

$execHelper = Join-Path $execRoot "operator-bridge\src\WorkspaceOperator\bin\Release\net10.0-windows\WorkspaceOperator.exe"
New-Item -ItemType Directory -Path (Split-Path -Parent $execHelper) -Force | Out-Null
Set-Content -LiteralPath $execHelper -Value "stale-helper" -Encoding ASCII
Assert-WrapperFailure $execRoot "WOP_LIVE_PREEXISTING_HELPER_OUTPUT"
Remove-Item -LiteralPath $execHelper -Force

$execProbe = Join-Path $execRoot "operator-bridge\src\FirefoxAdapter\ignored-probe.js"
Add-Content -LiteralPath (Join-Path $execRoot ".git\info\exclude") -Value "/operator-bridge/src/FirefoxAdapter/ignored-probe.js"
Set-Content -LiteralPath $execProbe -Value "ignored-frontend" -Encoding ASCII
Assert-WrapperFailure $execRoot "WOP_LIVE_EXECUTION_WORKTREE_DIRTY"
Remove-Item -LiteralPath $execProbe -Force

$runtimeState = Join-Path $fixtureLocal "WorkspaceControl\OperatorBridge\DevRuntime\runtime.json"
if (Test-Path -LiteralPath $runtimeState) { throw "PRODUCTION_REGRESSION_RUNTIME_STATE_CREATED" }
$afterFirefox = @(Get-Process firefox -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id | Sort-Object)
$afterOperator = @(Get-Process WorkspaceOperator -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id | Sort-Object)
if (@(Compare-Object $beforeFirefox $afterFirefox).Count -ne 0) { throw "PRODUCTION_REGRESSION_FIREFOX_PROCESS_CHANGED" }
if (@(Compare-Object $beforeOperator $afterOperator).Count -ne 0) { throw "PRODUCTION_REGRESSION_OPERATOR_PROCESS_CHANGED" }

Write-Host ("PRODUCTION_WOP_LIVE_EXECUTION_ROOT=" + $execRoot)
Write-Host "PRODUCTION_WOP_LIVE_REGRESSION=PASS"
