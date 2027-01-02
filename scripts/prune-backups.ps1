#requires -RunAsAdministrator
[CmdletBinding()]
param(
    [ValidateRange(1, 3650)]
    [int]$Keep = 30,
    [string]$EnvFile = 'apps/server/.env'
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Root = Split-Path -Parent $PSScriptRoot
$Server = Join-Path $Root 'apps\server'
. (Join-Path $PSScriptRoot 'load-server-env.ps1') -EnvFile $EnvFile

$Python = Join-Path $Server '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw 'Python environment missing. Run scripts/install-api-task.ps1 first.'
}
if ([string]::IsNullOrWhiteSpace($env:VETMED_BACKUP_DIR)) {
    throw 'VETMED_BACKUP_DIR is not configured. Set a dedicated backup destination before pruning.'
}
$Destination = [IO.Path]::GetFullPath($env:VETMED_BACKUP_DIR)
if (!(Test-Path -LiteralPath $Destination -PathType Container)) {
    throw "Configured backup destination is unavailable: $Destination"
}
if (!(Test-Path -LiteralPath $Destination -PathType Container)) {
    throw 'Backup destination must be an existing directory.'
}

Write-Host "Verified retention policy: keep at least $Keep newest valid backups." -ForegroundColor Cyan
Write-Host 'Each candidate is decrypted and integrity-checked before it can be deleted.' -ForegroundColor Cyan
Write-Host 'Corrupt, unreadable, or changed files are preserved for manual review.' -ForegroundColor Yellow
Write-Host 'The passphrase is requested interactively and is not saved by this script.' -ForegroundColor Cyan

Push-Location $Server
try {
    & $Python -m app.backup_tool prune --destination $Destination --keep $Keep
    if ($LASTEXITCODE -ne 0) {
        throw "Verified backup retention failed with exit code $LASTEXITCODE. No unverified file should be removed."
    }
}
finally {
    Pop-Location
}
