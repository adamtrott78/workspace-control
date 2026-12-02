[CmdletBinding()]
param(
  [string]$RepositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
)

$ErrorActionPreference = "Stop"
$sourceRoot = [System.IO.Path]::GetFullPath($RepositoryRoot)
$sha = (git -C $sourceRoot rev-parse HEAD).Trim().ToLowerInvariant()
if ($LASTEXITCODE -ne 0 -or $sha -notmatch "^[0-9a-f]{40}$") { throw "PRODUCTION_REGRESSION_SOURCE_SHA_UNAVAILABLE" }

$fixtureLocal = Join-Path $env:RUNNER_TEMP ("wop-live-production-" + [guid]::NewGuid().ToString("N"))
$env:LOCALAPPDATA = $fixtureLocal
$commandDirectory = Join-Path $fixtureLocal "Microsoft\WindowsApps"
New-Item -ItemType Directory -Path $commandDirectory -Force | Out-Null
$env:PATH = $commandDirectory + ";" + $env:PATH

$beforeFirefox = @(Get-Process firefox -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id | Sort-Object)
$beforeOperator = @(Get-Process WorkspaceOperator -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id | Sort-Object)

$devCheckout = Join-Path $fixtureLocal "WorkspaceControl\OperatorBridge\DevCheckout"
git clone --no-local $sourceRoot $devCheckout
if ($LASTEXITCODE -ne 0) { throw "PRODUCTION_REGRESSION_DEV_CLONE_FAILED" }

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
$shimOut = Join-Path $env:RUNNER_TEMP ("wop-live-shim-" + [guid]::NewGuid().ToString("N") + ".out")
$shimErr = Join-Path $env:RUNNER_TEMP ("wop-live-shim-" + [guid]::NewGuid().ToString("N") + ".err")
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
if ($execFrontendBlob -ne "ebaeec5366e1f0ba71cfd4e4ad0a526bec834b3a") { throw ("PRODUCTION_REGRESSION_FRONTEND_BLOB_MISMATCH:" + $execFrontendBlob) }
if (Test-Path -LiteralPath (Join-Path $execRoot "operator-bridge\src\FirefoxAdapter\ignored-probe.js")) { throw "PRODUCTION_REGRESSION_DIRTY_FRONTEND_COPIED" }
if (Test-Path -LiteralPath (Join-Path $execRoot "operator-bridge\src\WorkspaceOperator\bin\Release\net10.0-windows\WorkspaceOperator.exe")) { throw "PRODUCTION_REGRESSION_DIRTY_HELPER_COPIED" }
if (Test-Path -LiteralPath $cache) { throw "PRODUCTION_REGRESSION_MUTABLE_CACHE_NOT_CLEARED" }

function Assert-WrapperFailure([string]$Root, [string]$Code) {
  $stdout = Join-Path $env:RUNNER_TEMP ("wrapper-" + [guid]::NewGuid().ToString("N") + ".out")
  $stderr = Join-Path $env:RUNNER_TEMP ("wrapper-" + [guid]::NewGuid().ToString("N") + ".err")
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
