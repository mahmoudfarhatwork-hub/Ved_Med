#requires -RunAsAdministrator
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:OS -ne 'Windows_NT') { throw 'This safety test requires Windows.' }
$serviceName = 'postgresql-x64-17'
$originalRoot = Join-Path $env:ProgramFiles 'PostgreSQL\17'
$targetRoot = Join-Path $env:ProgramFiles 'VetMedPostgreSQL17-CI'
$checkScript = Join-Path $PSScriptRoot 'assert-postgres17-install-safe.ps1'

if (!(Test-Path -LiteralPath $checkScript -PathType Leaf)) {
    throw "PostgreSQL isolation safety helper is missing: $checkScript"
}
$serviceBefore = Get-Service -Name $serviceName -ErrorAction Stop
$detailsBefore = Get-CimInstance -ClassName Win32_Service -Filter "Name='$serviceName'" -ErrorAction Stop
if ($serviceBefore.Status -ne 'Stopped' -or $detailsBefore.StartMode -ne 'Disabled') {
    throw 'The original PostgreSQL 17 service must be stopped and disabled before the protection test.'
}
if (!(Test-Path -LiteralPath $originalRoot -PathType Container)) {
    throw "The original PostgreSQL 17 directory is missing: $originalRoot"
}

$registryBefore = @()
$registryRoot = 'HKLM:\SOFTWARE\PostgreSQL\Installations'
if (Test-Path -LiteralPath $registryRoot) {
    foreach ($key in @(Get-ChildItem -LiteralPath $registryRoot)) {
        $props = Get-ItemProperty -LiteralPath $key.PSPath
        $registryBefore += [pscustomobject]@{
            Name = $key.PSChildName
            Version = [string]$props.Version
            VersionMajor = [string]$props.VersionMajor
            BaseDirectory = [string]$props.'Base Directory'
            ServiceId = [string]$props.'Service ID'
        }
    }
}
$registrySnapshot = ConvertTo-Json -InputObject @($registryBefore) -Depth 4 -Compress

$blocked = $false
try {
    & $checkScript -ManagedServiceName 'VetMedPostgreSQL17' -PostgresInstallRoot $targetRoot
}
catch {
    if ($_.Exception.Message -notmatch 'unmanaged PostgreSQL 17 installation') { throw }
    $blocked = $true
    Write-Host '[PASS] Existing PostgreSQL 17 was detected and the installer path was blocked.' -ForegroundColor Green
}
if (!$blocked) {
    throw 'The safety helper did not block an existing PostgreSQL 17 installation.'
}

$serviceAfter = Get-Service -Name $serviceName -ErrorAction Stop
$detailsAfter = Get-CimInstance -ClassName Win32_Service -Filter "Name='$serviceName'" -ErrorAction Stop
if (
    $serviceAfter.Status -ne $serviceBefore.Status -or
    $detailsAfter.StartMode -ne $detailsBefore.StartMode -or
    [string]$detailsAfter.PathName -cne [string]$detailsBefore.PathName
) {
    throw 'The existing PostgreSQL 17 Windows service changed during the read-only protection test.'
}
if (!(Test-Path -LiteralPath $originalRoot -PathType Container)) {
    throw 'The original PostgreSQL 17 installation directory disappeared during the protection test.'
}

$registryAfter = @()
if (Test-Path -LiteralPath $registryRoot) {
    foreach ($key in @(Get-ChildItem -LiteralPath $registryRoot)) {
        $props = Get-ItemProperty -LiteralPath $key.PSPath
        $registryAfter += [pscustomobject]@{
            Name = $key.PSChildName
            Version = [string]$props.Version
            VersionMajor = [string]$props.VersionMajor
            BaseDirectory = [string]$props.'Base Directory'
            ServiceId = [string]$props.'Service ID'
        }
    }
}
$registryAfterSnapshot = ConvertTo-Json -InputObject @($registryAfter) -Depth 4 -Compress
if ($registryAfterSnapshot -cne $registrySnapshot) {
    throw 'The PostgreSQL installation registry entries changed during the read-only protection test.'
}
if (Test-Path -LiteralPath $targetRoot) {
    throw 'The protection test unexpectedly created the isolated Vet med install path.'
}

Write-Host '[PASS] Original PostgreSQL 17 service, registry registration and install directory remained unchanged.' -ForegroundColor Green
