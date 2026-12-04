# This helper is called only by the Windows CI workflow on a disposable GitHub-hosted runner.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'This cleanup is restricted to disposable GitHub-hosted runners.'
}

$knownServiceNames = @('postgresql-x64-17', 'VetMedPostgreSQL17')
foreach ($serviceName in $knownServiceNames) {
    $service = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
    if ($service -and $service.Status -ne 'Stopped') {
        Write-Host "[INFO] Stopping image-provided service $serviceName."
        Stop-Service -Name $serviceName -Force -ErrorAction Stop
        (Get-Service -Name $serviceName -ErrorAction Stop).WaitForStatus(
            [System.ServiceProcess.ServiceControllerStatus]::Stopped,
            [TimeSpan]::FromSeconds(30)
        )
    }
}

$deadline = [DateTime]::UtcNow.AddSeconds(30)
do {
    $runningPostgres = @(Get-Process -Name postgres, pg_ctl -ErrorAction SilentlyContinue)
    if ($runningPostgres.Count -eq 0) { break }
    Start-Sleep -Seconds 1
} while ([DateTime]::UtcNow -lt $deadline)

if ($runningPostgres.Count -gt 0) {
    $processNames = ($runningPostgres | ForEach-Object { "$($_.Name):$($_.Id)" }) -join ', '
    throw "PostgreSQL processes remain active; refusing to remove an in-use database: $processNames"
}

foreach ($port in @(5432, 5433, 55432)) {
    $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
    if ($listeners.Count -gt 0) {
        throw "TCP port $port is still listening; refusing to alter an existing database service."
    }
}

$winget = (Get-Command winget.exe -ErrorAction Stop).Source
$inventory = @(& $winget list --id PostgreSQL.PostgreSQL.17 --exact --source winget --accept-source-agreements --disable-interactivity 2>&1)
$inventoryExit = $LASTEXITCODE
$inventoryText = $inventory -join [Environment]::NewLine

if ($inventoryText -match '(?i)PostgreSQL\.PostgreSQL\.17') {
    Write-Host '[INFO] Removing the PostgreSQL 17 package installed in the hosted runner image.'
    $uninstallOutput = @(& $winget uninstall --id PostgreSQL.PostgreSQL.17 --exact --source winget --scope machine --silent --accept-source-agreements --disable-interactivity 2>&1)
    $uninstallExit = $LASTEXITCODE
    if ($uninstallExit -ne 0) {
        throw "WinGet could not remove the image-provided PostgreSQL package (exit $uninstallExit): $($uninstallOutput -join ' ')"
    }
} elseif ($inventoryExit -ne 0 -and $inventoryText -notmatch '(?i)no installed package|no package found|no installed') {
    throw "Could not determine whether PostgreSQL 17 is preinstalled (WinGet exit $inventoryExit): $inventoryText"
}

$remainingServices = @(Get-Service -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -match 'postgresql-x64-17|VetMedPostgreSQL17'
})
$remainingProcesses = @(Get-Process -Name postgres, pg_ctl -ErrorAction SilentlyContinue)
if ($remainingServices.Count -gt 0 -or $remainingProcesses.Count -gt 0) {
    throw 'PostgreSQL 17 service or process remained after WinGet uninstall.'
}

# Hosted runners are disposable. Remove only this exact image-owned PG17
# directory, and only after service/process/listener checks prove it is idle.
$runnerPostgresRoot = Join-Path $env:ProgramFiles 'PostgreSQL\17'
if (Test-Path -LiteralPath $runnerPostgresRoot) {
    foreach ($port in @(5432, 5433, 55432)) {
        $listeners = @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue)
        if ($listeners.Count -gt 0) {
            throw "TCP port $port became active during cleanup; leaving $runnerPostgresRoot untouched."
        }
    }
    Remove-Item -LiteralPath $runnerPostgresRoot -Recurse -Force
}

if (Test-Path -LiteralPath $runnerPostgresRoot) {
    throw "The image PostgreSQL directory remains after cleanup: $runnerPostgresRoot"
}

$otherPostgresServices = @(Get-Service -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -match 'postgresql' -and $_.Name -notmatch 'postgresql-x64-17'
})
if ($otherPostgresServices.Count -gt 0) {
    $names = ($otherPostgresServices | ForEach-Object { $_.Name }) -join ', '
    throw "Other PostgreSQL services exist on the runner; clean install cannot be guaranteed: $names"
}

$afterInventory = @(& $winget list --id PostgreSQL.PostgreSQL.17 --exact --source winget --accept-source-agreements --disable-interactivity 2>&1)
if (($afterInventory -join [Environment]::NewLine) -match '(?i)PostgreSQL\.PostgreSQL\.17') {
    throw 'WinGet still reports PostgreSQL 17 as installed after cleanup.'
}

Write-Host '[PASS] Hosted runner has no preinstalled PostgreSQL 17 package, service, process, install directory, or active listener.' -ForegroundColor Green
