# Installs current-user executable shims for the Workspace Operator dev lifecycle.
[CmdletBinding()]
param(
  [switch]$Remove
)

$ErrorActionPreference = "Stop"

$legacyBegin = "# BEGIN WORKSPACE OPERATOR COMMANDS V1"
$legacyEnd = "# END WORKSPACE OPERATOR COMMANDS V1"
$shimMarker = "@rem workspace-control-owned:wop-command-v2"
$driverMarker = "# workspace-control-owned:wop-driver-v2"
$commandRoot = Join-Path $env:LOCALAPPDATA "WorkspaceControl\OperatorBridge\Commands"
$commandDirectory = Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps"
$driverPath = Join-Path $commandRoot "wop-driver.ps1"
$legacyProfilePath = $PROFILE.CurrentUserAllHosts
$commandNames = @(
  "wop",
  "wop-d4",
  "wop-e1",
  "wop-e2",
  "wop-e3",
  "wop-live",
  "wop-up",
  "wop-down",
  "wop-reset",
  "wop-status",
  "wop-self-test"
)

function Remove-LegacyProfileBlock {
  if (-not (Test-Path -LiteralPath $legacyProfilePath -PathType Leaf)) {
    Write-Host "WORKSPACE_OPERATOR_LEGACY_PROFILE_BLOCK=ABSENT"
    return
  }

  $content = Get-Content -LiteralPath $legacyProfilePath -Raw
  $pattern = "(?ms)^" +
    [regex]::Escape($legacyBegin) +
    "\r?\n.*?^" +
    [regex]::Escape($legacyEnd) +
    "\r?\n?"
  $updated = [regex]::Replace($content, $pattern, "")

  if ($updated -ne $content) {
    Set-Content -LiteralPath $legacyProfilePath -Value $updated.TrimEnd() -Encoding UTF8
    Write-Host "WORKSPACE_OPERATOR_LEGACY_PROFILE_BLOCK=REMOVED"
  } else {
    Write-Host "WORKSPACE_OPERATOR_LEGACY_PROFILE_BLOCK=ABSENT"
  }
}

function Test-CommandDirectoryOnPath {
  $expected = [System.IO.Path]::GetFullPath($commandDirectory).TrimEnd("\")
  foreach ($entry in ($env:PATH -split ";")) {
    if ([string]::IsNullOrWhiteSpace($entry)) { continue }
    try {
      $expanded = [Environment]::ExpandEnvironmentVariables($entry)
      $actual = [System.IO.Path]::GetFullPath($expanded).TrimEnd("\")
      if ($actual.Equals(
        $expected,
        [System.StringComparison]::OrdinalIgnoreCase)) {
        return $true
      }
    } catch {}
  }
  return $false
}

function Assert-OwnedOrAbsent([string]$Path, [string]$ExpectedMarker) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return }
  $firstLine = Get-Content -LiteralPath $Path -TotalCount 1
  if ($firstLine -ne $ExpectedMarker) {
    throw "WOP_COMMAND_PATH_COLLISION:$Path"
  }
}

function Remove-OwnedFile([string]$Path, [string]$ExpectedMarker) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return }
  Assert-OwnedOrAbsent $Path $ExpectedMarker
  Remove-Item -LiteralPath $Path -Force
}

Remove-LegacyProfileBlock

if (-not (Test-Path -LiteralPath $commandDirectory -PathType Container)) {
  throw "WOP_WINDOWS_APPS_DIRECTORY_MISSING:$commandDirectory"
}
if (-not (Test-CommandDirectoryOnPath)) {
  throw "WOP_WINDOWS_APPS_NOT_ON_PATH:$commandDirectory"
}

if ($Remove) {
  foreach ($name in $commandNames) {
    Remove-OwnedFile (Join-Path $commandDirectory ($name + ".cmd")) $shimMarker
  }
  Remove-OwnedFile $driverPath $driverMarker
  if (Test-Path -LiteralPath $commandRoot -PathType Container) {
    $remaining = @(Get-ChildItem -LiteralPath $commandRoot -Force -ErrorAction SilentlyContinue)
    if ($remaining.Count -eq 0) {
      Remove-Item -LiteralPath $commandRoot -Force
    }
  }
  Write-Host "WORKSPACE_OPERATOR_COMMANDS_REMOVED=PASS"
  Write-Host ("COMMAND_DIRECTORY=" + $commandDirectory)
  return
}

$probe = Join-Path $commandDirectory ("wop-write-probe-" + [guid]::NewGuid().ToString("N") + ".tmp")
try {
  Set-Content -LiteralPath $probe -Value "probe" -Encoding ASCII
} finally {
  Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue
}
Write-Host "WORKSPACE_OPERATOR_COMMAND_PATH=PASS"

New-Item -ItemType Directory -Path $commandRoot -Force | Out-Null

$driver = @'
# workspace-control-owned:wop-driver-v2
[CmdletBinding()]
param(
  [ValidateSet("smoke","reset","restart","start","online","live","d4","e1","e2","e3","stop","offline","status","self-test")]
  [string]$Action = "status",
  [string]$Sha = "",
  [switch]$VerifySourceOnly
)

$ErrorActionPreference = "Stop"

try {
  $W = Join-Path $env:LOCALAPPDATA "WorkspaceControl\OperatorBridge\DevCheckout"
  if (-not (Test-Path -LiteralPath (Join-Path $W ".git") -PathType Container)) {
    throw "WOP_DEV_CHECKOUT_MISSING:$W"
  }

  if ([string]::Equals($Action, "d4", [System.StringComparison]::OrdinalIgnoreCase) -and
      [string]::IsNullOrWhiteSpace($Sha)) {
    git -C $W fetch --force --depth=1 origin workspace-semantic-execution-migration-v1
    if ($LASTEXITCODE -ne 0) { throw "WOP_D4_BRANCH_FETCH_FAILED" }
    $Sha = (git -C $W rev-parse FETCH_HEAD).Trim().ToLowerInvariant()
    if ($LASTEXITCODE -ne 0 -or $Sha -notmatch "^[0-9a-f]{40}$") {
      throw "WOP_D4_BRANCH_HEAD_UNAVAILABLE"
    }
  }

  if ([string]::Equals($Action, "e1", [System.StringComparison]::OrdinalIgnoreCase) -and
      [string]::IsNullOrWhiteSpace($Sha)) {
    git -C $W fetch --force --depth=1 origin workspace-semantic-execution-migration-v1
    if ($LASTEXITCODE -ne 0) { throw "WOP_E1_BRANCH_FETCH_FAILED" }
    $Sha = (git -C $W rev-parse FETCH_HEAD).Trim().ToLowerInvariant()
    if ($LASTEXITCODE -ne 0 -or $Sha -notmatch "^[0-9a-f]{40}$") {
      throw "WOP_E1_BRANCH_HEAD_UNAVAILABLE"
    }
  }

  if ([string]::Equals($Action, "e2", [System.StringComparison]::OrdinalIgnoreCase) -and
      [string]::IsNullOrWhiteSpace($Sha)) {
    git -C $W fetch --force --depth=1 origin workspace-semantic-execution-migration-v1
    if ($LASTEXITCODE -ne 0) { throw "WOP_E2_BRANCH_FETCH_FAILED" }
    $Sha = (git -C $W rev-parse FETCH_HEAD).Trim().ToLowerInvariant()
    if ($LASTEXITCODE -ne 0 -or $Sha -notmatch "^[0-9a-f]{40}$") {
      throw "WOP_E2_BRANCH_HEAD_UNAVAILABLE"
    }
  }

  if ([string]::Equals($Action, "live", [System.StringComparison]::OrdinalIgnoreCase) -and
      [string]::IsNullOrWhiteSpace($Sha)) {
    throw "WOP_LIVE_SHA_REQUIRED"
  }

  if ([string]::Equals($Action, "e3", [System.StringComparison]::OrdinalIgnoreCase) -and
      [string]::IsNullOrWhiteSpace($Sha)) {
    git -C $W fetch --force --depth=1 origin workspace-semantic-execution-migration-v1
    if ($LASTEXITCODE -ne 0) { throw "WOP_E3_BRANCH_FETCH_FAILED" }
    $Sha = (git -C $W rev-parse FETCH_HEAD).Trim().ToLowerInvariant()
    if ($LASTEXITCODE -ne 0 -or $Sha -notmatch "^[0-9a-f]{40}$") {
      throw "WOP_E3_BRANCH_HEAD_UNAVAILABLE"
    }
  }

  $ExecutionRoot = $W
  if (-not [string]::IsNullOrWhiteSpace($Sha)) {
    if ($Sha -notmatch "^[0-9a-fA-F]{40}$") {
      throw "WOP_SHA_INVALID:$Sha"
    }

    if ([string]::Equals($Action, "live", [System.StringComparison]::OrdinalIgnoreCase)) {
      $originUrl = (git -C $W remote get-url origin).Trim()
      if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($originUrl)) {
        throw "WOP_LIVE_ORIGIN_UNAVAILABLE"
      }

      $liveRoot = Join-Path $env:LOCALAPPDATA "WorkspaceControl\OperatorBridge\LiveExecutions"
      New-Item -ItemType Directory -Path $liveRoot -Force | Out-Null
      $ExecutionRoot = Join-Path $liveRoot ("exec-" + $Sha.ToLowerInvariant() + "-" + [guid]::NewGuid().ToString("N"))
      New-Item -ItemType Directory -Path $ExecutionRoot -Force | Out-Null
      git init $ExecutionRoot
      if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_GIT_INIT_FAILED" }
      git -C $ExecutionRoot config --local core.hooksPath NUL
      git -C $ExecutionRoot config --local core.autocrlf false
      git -C $ExecutionRoot config --local core.safecrlf true
      git -C $ExecutionRoot config --local core.longpaths true
      git -C $ExecutionRoot remote add origin $originUrl
      if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_REMOTE_ADD_FAILED" }
      git -C $ExecutionRoot fetch --force --depth=1 origin $Sha
      if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_EXACT_FETCH_FAILED:$Sha" }
      git -C $ExecutionRoot checkout --detach FETCH_HEAD
      if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_CHECKOUT_FAILED:$Sha" }
    } else {
      git -C $W fetch --force --depth=1 origin workspace-semantic-execution-migration-v1
      if ($LASTEXITCODE -ne 0) { throw "WOP_BRANCH_FETCH_FAILED" }

      $branchHead = (git -C $W rev-parse FETCH_HEAD).Trim().ToLowerInvariant()
      if ($LASTEXITCODE -ne 0 -or $branchHead -notmatch "^[0-9a-f]{40}$") {
        throw "WOP_BRANCH_HEAD_UNAVAILABLE"
      }

      if ($branchHead -eq $Sha.ToLowerInvariant()) {
        git -C $W checkout --detach FETCH_HEAD
      } else {
        git -C $W fetch --force --depth=1 origin $Sha
        if ($LASTEXITCODE -ne 0) { throw "WOP_EXACT_FETCH_FAILED:$Sha" }
        git -C $W checkout --detach FETCH_HEAD
      }
      if ($LASTEXITCODE -ne 0) { throw "WOP_CHECKOUT_FAILED:$Sha" }
    }

    $actual = (git -C $ExecutionRoot rev-parse HEAD).Trim().ToLowerInvariant()
    if ($LASTEXITCODE -ne 0 -or $actual -ne $Sha.ToLowerInvariant()) {
      throw "WOP_CHECKOUT_MISMATCH:$actual"
    }

    git -C $ExecutionRoot cat-file -e ($actual + "^{tree}")
    if ($LASTEXITCODE -ne 0) {
      throw "WOP_CHECKOUT_TREE_UNAVAILABLE:$actual"
    }

    if ([string]::Equals($Action, "live", [System.StringComparison]::OrdinalIgnoreCase)) {
      $dirty = @(git -C $ExecutionRoot status --porcelain=v1 --untracked-files=all --ignored)
      if ($LASTEXITCODE -ne 0) { throw "WOP_LIVE_WORKTREE_STATUS_FAILED" }
      if ($dirty.Count -ne 0) { throw ("WOP_LIVE_EXECUTION_WORKTREE_DIRTY:" + ($dirty -join "|")) }

      $liveInputs = [ordered]@{
        "operator-bridge/tools/run-live-wop.ps1" = "WOP_LIVE_WRAPPER_WORKTREE_MISMATCH"
        "operator-bridge/tools/workspace-operator-dev.ps1" = "WOP_LIVE_FRONTEND_WORKTREE_MISMATCH"
      }
      foreach ($entry in $liveInputs.GetEnumerator()) {
        $relative = [string]$entry.Key
        $absolute = Join-Path $ExecutionRoot ($relative -replace "/", "\")
        if (-not (Test-Path -LiteralPath $absolute -PathType Leaf)) {
          throw ("WOP_LIVE_EXECUTION_INPUT_MISSING:" + $relative)
        }
        $expectedBlob = (git -C $ExecutionRoot rev-parse ($actual + ":" + $relative)).Trim().ToLowerInvariant()
        if ($LASTEXITCODE -ne 0 -or $expectedBlob -notmatch "^[0-9a-f]{40}$") {
          throw ("WOP_LIVE_EXPECTED_BLOB_UNAVAILABLE:" + $relative)
        }
        $workingBlob = (git -C $ExecutionRoot hash-object ("--path=" + $relative) -- $absolute).Trim().ToLowerInvariant()
        if ($LASTEXITCODE -ne 0 -or $workingBlob -notmatch "^[0-9a-f]{40}$") {
          throw ("WOP_LIVE_WORKTREE_BLOB_UNAVAILABLE:" + $relative)
        }
        if ($workingBlob -ne $expectedBlob) {
          throw ([string]$entry.Value + ":expected=" + $expectedBlob + ":actual=" + $workingBlob)
        }
      }

      $acceptedFrontend = (git -C $ExecutionRoot rev-parse ($actual + ":operator-bridge/tools/workspace-operator-dev.ps1")).Trim().ToLowerInvariant()
      if ($LASTEXITCODE -ne 0 -or $acceptedFrontend -ne "c3b8213a83e36da760ec8bec839081af4246f384") {
        throw "WOP_LIVE_FRONTEND_NOT_ACCEPTED_SUCCESSOR:$acceptedFrontend"
      }

      $helper = Join-Path $ExecutionRoot "operator-bridge\src\WorkspaceOperator\bin\Release\net10.0-windows\WorkspaceOperator.exe"
      if (Test-Path -LiteralPath $helper -PathType Leaf) {
        throw "WOP_LIVE_PREEXISTING_HELPER_OUTPUT:$helper"
      }

    }
  }

  $engine = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
  if (-not (Test-Path -LiteralPath $engine -PathType Leaf)) {
    throw "WOP_POWERSHELL_ENGINE_MISSING:$engine"
  }

  if ([string]::Equals($Action, "d4", [System.StringComparison]::OrdinalIgnoreCase)) {
    $script = Join-Path $W "operator-bridge\tools\run-stage12-wop.ps1"
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
      throw "WOP_D4_SCRIPT_MISSING:$script"
    }
    & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script -RepositoryRoot $W
  } elseif ([string]::Equals($Action, "live", [System.StringComparison]::OrdinalIgnoreCase)) {
    $script = Join-Path $ExecutionRoot "operator-bridge\tools\run-live-wop.ps1"
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
      throw "WOP_LIVE_SCRIPT_MISSING:$script"
    }
    if ($VerifySourceOnly) {
      & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script -RepositoryRoot $ExecutionRoot -ExpectedSha $Sha -VerifySourceOnly
    } else {
      & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script -RepositoryRoot $ExecutionRoot -ExpectedSha $Sha
    }
  } elseif ([string]::Equals($Action, "e1", [System.StringComparison]::OrdinalIgnoreCase)) {
    $script = Join-Path $W "operator-bridge\tools\run-research-iterate-e1-wop.ps1"
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
      throw "WOP_E1_SCRIPT_MISSING:$script"
    }
    & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script -RepositoryRoot $W
  } elseif ([string]::Equals($Action, "e2", [System.StringComparison]::OrdinalIgnoreCase)) {
    $script = Join-Path $W "operator-bridge\tools\run-research-iterate-e2-wop.ps1"
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
      throw "WOP_E2_SCRIPT_MISSING:$script"
    }
    & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script -RepositoryRoot $W
  } elseif ([string]::Equals($Action, "e3", [System.StringComparison]::OrdinalIgnoreCase)) {
    $script = Join-Path $W "operator-bridge\tools\run-research-iterate-e3-wop.ps1"
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
      throw "WOP_E3_SCRIPT_MISSING:$script"
    }
    & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script -RepositoryRoot $W
  } else {
    $script = Join-Path $W "operator-bridge\tools\workspace-operator-dev.ps1"
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
      throw "WOP_SCRIPT_MISSING:$script"
    }
    & $engine -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script $Action -RepositoryRoot $W
  }
  $exitCode = $LASTEXITCODE
  if ($exitCode -ne 0) {
    throw "WOP_ACTION_FAILED:${Action}:${exitCode}"
  }
  exit 0
} catch {
  Write-Error $_
  exit 1
}
'@

$driverTemp = $driverPath + "." + [guid]::NewGuid().ToString("N") + ".tmp"
Set-Content -LiteralPath $driverTemp -Value $driver -Encoding UTF8
if (Test-Path -LiteralPath $driverPath -PathType Leaf) {
  Assert-OwnedOrAbsent $driverPath $driverMarker
}
Move-Item -LiteralPath $driverTemp -Destination $driverPath -Force

$shimActions = [ordered]@{
  "wop" = ""
  "wop-d4" = "d4"
  "wop-e1" = "e1"
  "wop-e2" = "e2"
  "wop-e3" = "e3"
  "wop-live" = "live"
  "wop-up" = "start"
  "wop-down" = "stop"
  "wop-reset" = "reset"
  "wop-status" = "status"
  "wop-self-test" = "self-test"
}

foreach ($entry in $shimActions.GetEnumerator()) {
  $path = Join-Path $commandDirectory ($entry.Key + ".cmd")
  Assert-OwnedOrAbsent $path $shimMarker

  $actionPrefix = if ([string]::IsNullOrWhiteSpace([string]$entry.Value)) {
    ""
  } else {
    ([string]$entry.Value) + " "
  }

  $shim = @"
$shimMarker
@echo off
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "$driverPath" $actionPrefix%*
exit /b %ERRORLEVEL%
"@
  Set-Content -LiteralPath $path -Value $shim -Encoding ASCII
}

Write-Host "WORKSPACE_OPERATOR_COMMANDS_INSTALLED=PASS"
Write-Host ("COMMAND_DIRECTORY=" + $commandDirectory)
Write-Host ("DRIVER_PATH=" + $driverPath)
Write-Host "COMMANDS=wop,wop-d4,wop-e1,wop-e2,wop-e3,wop-live,wop-up,wop-down,wop-reset,wop-status,wop-self-test"
