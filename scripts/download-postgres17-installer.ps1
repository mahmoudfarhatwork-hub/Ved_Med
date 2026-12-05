# Download the official PostgreSQL 17 EDB installer through the WinGet source.
# This script downloads only; it does not install, stop, or remove any database.
[CmdletBinding()]
param(
    [string]$DownloadDirectory = ''
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'The PostgreSQL installer download step is restricted to GitHub-hosted CI runners.'
}
$winget = Get-Command winget.exe -ErrorAction Stop
if ([string]::IsNullOrWhiteSpace($DownloadDirectory)) {
    $DownloadDirectory = Join-Path $env:RUNNER_TEMP 'vetmed-postgresql17-installer'
}
$DownloadDirectory = [IO.Path]::GetFullPath($DownloadDirectory)
New-Item -ItemType Directory -Force -Path $DownloadDirectory | Out-Null

$downloadOutput = @(& $winget.Source download --id PostgreSQL.PostgreSQL.17 --exact --source winget --download-directory $DownloadDirectory --accept-source-agreements --accept-package-agreements 2>&1)
$downloadExit = $LASTEXITCODE
Write-Host ($downloadOutput -join [Environment]::NewLine)
if ($downloadExit -ne 0) {
    throw "WinGet could not download the PostgreSQL 17 installer (exit code $downloadExit)."
}

$installers = @(Get-ChildItem -LiteralPath $DownloadDirectory -Recurse -File -Filter '*.exe' |
    Where-Object { $_.Name -match '(?i)^postgresql[ _-]*17.*\.exe)
if ($installers.Count -ne 1) {
    $found = ($installers | ForEach-Object { $_.FullName }) -join '; '
    throw "Expected exactly one PostgreSQL 17 x64 Windows installer; found $($installers.Count): $found"
}

$installer = $installers[0]
$signature = Get-AuthenticodeSignature -FilePath $installer.FullName
if ($signature.Status -ne 'Valid') {
    throw "The downloaded PostgreSQL installer signature is not valid: $($signature.Status)"
}
if (!$signature.SignerCertificate -or $signature.SignerCertificate.Subject -notmatch '(?i)EnterpriseDB') {
    throw "The downloaded PostgreSQL installer is not signed by the expected EnterpriseDB publisher: $($signature.SignerCertificate.Subject)"
}

$hash = (Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256).Hash
Write-Host "[PASS] PostgreSQL 17 installer downloaded and signature verified: $($installer.FullName)" -ForegroundColor Green
Write-Host "[INFO] SHA-256: $hash"

if ([string]::IsNullOrWhiteSpace($env:GITHUB_ENV)) {
    throw 'GITHUB_ENV is not available; cannot pass the verified installer path to the first-run test.'
}
[IO.File]::AppendAllText($env:GITHUB_ENV, "VETMED_POSTGRES_INSTALLER_PATH=$($installer.FullName)$([Environment]::NewLine)", [Text.Encoding]::UTF8)
 })
if ($installers.Count -ne 1) {
    $found = ($installers | ForEach-Object { $_.FullName }) -join '; '
    throw "Expected exactly one PostgreSQL 17 x64 Windows installer; found $($installers.Count): $found"
}

$installer = $installers[0]
$signature = Get-AuthenticodeSignature -FilePath $installer.FullName
if ($signature.Status -ne 'Valid') {
    throw "The downloaded PostgreSQL installer signature is not valid: $($signature.Status)"
}
if (!$signature.SignerCertificate -or $signature.SignerCertificate.Subject -notmatch '(?i)EnterpriseDB') {
    throw "The downloaded PostgreSQL installer is not signed by the expected EnterpriseDB publisher: $($signature.SignerCertificate.Subject)"
}

$hash = (Get-FileHash -LiteralPath $installer.FullName -Algorithm SHA256).Hash
Write-Host "[PASS] PostgreSQL 17 installer downloaded and signature verified: $($installer.FullName)" -ForegroundColor Green
Write-Host "[INFO] SHA-256: $hash"

if ([string]::IsNullOrWhiteSpace($env:GITHUB_ENV)) {
    throw 'GITHUB_ENV is not available; cannot pass the verified installer path to the first-run test.'
}
[IO.File]::AppendAllText($env:GITHUB_ENV, "VETMED_POSTGRES_INSTALLER_PATH=$($installer.FullName)$([Environment]::NewLine)", [Text.Encoding]::UTF8)
