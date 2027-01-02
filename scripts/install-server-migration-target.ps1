#requires -RunAsAdministrator
[CmdletBinding()]
param(
    [string]$InstallDirectory = (Join-Path $env:ProgramFiles 'Vet med')
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:OS -ne 'Windows_NT') {
    throw 'Migration target preparation is supported on Windows only.'
}
$PackageRoot = Join-Path $InstallDirectory 'resources\server-package'
$FirstRunScript = Join-Path $PackageRoot 'scripts\first-run-local-server.ps1'
$PrepareTargetScript = Join-Path $PackageRoot 'scripts\prepare-server-migration-target.ps1'
foreach ($required in @($FirstRunScript, $PrepareTargetScript)) {
    if (!(Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Vet med server package is missing. Install the desktop using VETMED_SKIP_SERVER_SETUP=1 first: $required"
    }
}

$existingTask = Get-ScheduledTask -TaskName 'VetMed API' -ErrorAction SilentlyContinue
if ($existingTask) {
    throw 'A Vet med API task already exists on this PC. Refusing to replace an existing clinic host during migration target preparation.'
}
$existingListener = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
if ($existingListener.Count -gt 0) {
    throw 'TCP/8765 is already in use. Refusing to prepare a second Vet med API on this PC.'
}

Write-Host '[1/2] Provisioning a fresh, empty Vet med PostgreSQL host...' -ForegroundColor Cyan
& $FirstRunScript -PackageRoot $PackageRoot

Write-Host '[2/2] Preparing the one-time encrypted migration receiver...' -ForegroundColor Cyan
& $PrepareTargetScript

Write-Host ''
Write-Host '[STANDBY TARGET READY]' -ForegroundColor Green
Write-Host 'This PC is a separate empty standby server. Do NOT create its first administrator and do NOT let clinic employees use it.'
Write-Host 'Return to the old/source PC, discover this target in Vet med > Server Migration, then perform the final source snapshot and encrypted transfer.'
