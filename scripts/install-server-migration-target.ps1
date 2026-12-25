#requires -RunAsAdministrator
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InstallerPath,
    [string]$InstallDirectory = (Join-Path $env:ProgramFiles 'Vet med')
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:OS -ne 'Windows_NT') {
    throw 'Migration target preparation is supported on Windows only.'
}
if (!(Test-Path -LiteralPath $InstallerPath -PathType Leaf)) {
    throw "Vet med installer was not found: $InstallerPath"
}
$InstallerPath = (Resolve-Path -LiteralPath $InstallerPath).Path

$existingTask = Get-ScheduledTask -TaskName 'VetMed API' -ErrorAction SilentlyContinue
if ($existingTask) {
    throw 'A Vet med API task already exists on this PC. Refusing to replace an existing clinic host during migration target preparation.'
}
$existingListener = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
if ($existingListener.Count -gt 0) {
    throw 'TCP/8765 is already in use. Refusing to prepare a second Vet med API on this PC.'
}

# Bypass only the installer discovery hook. The target is intentionally
# created as a separate, empty standby host; no clinic clients should be
# redirected to it and no first administrator should be created yet.
$previousSkip = $env:VETMED_SKIP_SERVER_SETUP
try {
    $env:VETMED_SKIP_SERVER_SETUP = '1'
    Write-Host '[1/3] Installing the Vet med desktop and server package without auto-joining the existing clinic...' -ForegroundColor Cyan
    $installer = Start-Process -FilePath $InstallerPath -Wait -PassThru
    if ($installer.ExitCode -ne 0) {
        throw "Vet med installer failed or was cancelled (exit code $($installer.ExitCode))."
    }
}
finally {
    if ($null -eq $previousSkip) {
        Remove-Item Env:\VETMED_SKIP_SERVER_SETUP -ErrorAction SilentlyContinue
    } else {
        $env:VETMED_SKIP_SERVER_SETUP = $previousSkip
    }
}

$PackageRoot = Join-Path $InstallDirectory 'resources\server-package'
$FirstRunScript = Join-Path $PackageRoot 'scripts\first-run-local-server.ps1'
$PrepareTargetScript = Join-Path $PackageRoot 'scripts\prepare-server-migration-target.ps1'
foreach ($required in @($FirstRunScript, $PrepareTargetScript)) {
    if (!(Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "The installed migration target payload is incomplete: $required"
    }
}

Write-Host '[2/3] Provisioning a fresh, empty Vet med PostgreSQL host...' -ForegroundColor Cyan
& $FirstRunScript -PackageRoot $PackageRoot

Write-Host '[3/3] Preparing the one-time encrypted migration receiver...' -ForegroundColor Cyan
& $PrepareTargetScript

Write-Host ''
Write-Host '[STANDBY TARGET READY]' -ForegroundColor Green
Write-Host 'This PC is a separate empty standby server. Do NOT create its first administrator and do NOT let clinic employees use it.'
Write-Host 'Return to the old/source PC, discover this target in Vet med > Server Migration, then perform the final source snapshot and encrypted transfer.'
