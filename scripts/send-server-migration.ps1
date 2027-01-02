#requires -RunAsAdministrator
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [Parameter(Mandatory = $true)]
    [string]$TargetIPv4
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$InstallRoot = Join-Path $env:ProgramData 'VetMed'
$Python = Join-Path $InstallRoot 'apps\server\.venv\Scripts\python.exe'
$Sender = Join-Path $InstallRoot 'scripts\send-server-migration.py'

if (!(Test-Path -LiteralPath $Python -PathType Leaf)) {
    throw "The Vet med Python 3.14 runtime is missing: $Python"
}
if (!(Test-Path -LiteralPath $Sender -PathType Leaf)) {
    throw "The Vet med migration sender is missing: $Sender"
}
if (!(Test-Path -LiteralPath $BackupFile -PathType Leaf)) {
    throw "Encrypted migration backup was not found: $BackupFile"
}
$BackupFile = (Resolve-Path -LiteralPath $BackupFile).Path

Write-Host 'The sender verifies the target CA pin, transfers the encrypted archive over HTTPS, and checks the target receipt.' -ForegroundColor Cyan
& $Python $Sender --backup $BackupFile --target-ip $TargetIPv4
if ($LASTEXITCODE -ne 0) {
    throw "Vet med migration transfer failed (exit code $LASTEXITCODE). Do not proceed with target restore or reconnect clients."
}
