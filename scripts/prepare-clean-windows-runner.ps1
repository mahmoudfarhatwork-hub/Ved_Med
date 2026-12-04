# This helper is called only by the Windows CI workflow on a disposable GitHub-hosted runner.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted') {
    throw 'This cleanup is restricted to disposable GitHub-hosted runners.'
}

$runnerPostgresRoot = [System.IO.Path]::GetFullPath(
    (Join-Path $env:ProgramFiles 'PostgreSQL\17')
).TrimEnd('\')

# The image-provided package uses this exact service name. Do not remove a
# different PostgreSQL service or adopt a cluster belonging to another install.
$imageServiceName = 'postgresql-x64-17'
$managedService = Get-Service -Name 'VetMedPostgreSQL17' -ErrorAction SilentlyContinue
if ($managedService) {
    throw 'Unexpected VetMedPostgreSQL17 service exists before first-run setup; refusing to remove a Vet med-managed database.'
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

# WinGet's EDB uninstaller may leave the stopped Windows service registration
# behind. Delete it only when its executable path is inside the exact image-owned
# PostgreSQL 17 directory. A service with an unrelated path is never touched.
$imageService = Get-CimInstance -ClassName Win32_Service -Filter "Name='$imageServiceName'" -ErrorAction SilentlyContinue
if ($imageService) {
    $servicePath = [Environment]::ExpandEnvironmentVariables([string]$imageService.PathName)
    if (
        [string]::IsNullOrWhiteSpace($servicePath) -or
        $servicePath.IndexOf($runnerPostgresRoot, [System.StringComparison]::OrdinalIgnoreCase) -lt 0
    ) {
        throw "The $imageServiceName service does not point inside the hosted image PostgreSQL directory; refusing to delete it."
    }

    $service = Get-Service -Name $imageServiceName -ErrorAction Stop
    if ($service.Status -ne 'Stopped') {
        Stop-Service -Name $imageServiceName -Force -ErrorAction Stop
        (Get-Service -Name $imageServiceName -ErrorAction Stop).WaitForStatus(
            [System.ServiceProcess.ServiceControllerStatus]::Stopped,
            [TimeSpan]::FromSeconds(30)
        )
    }

    & sc.exe delete $imageServiceName | Out-Host
    $deleteExit = $LASTEXITCODE
    if ($deleteExit -ne 0 -and $deleteExit -ne 1072) {
        throw "Could not unregister the stopped image-owned PostgreSQL service (sc.exe exit $deleteExit)."
    }

    $serviceDeadline = [DateTime]::UtcNow.AddSeconds(30)
    do {
        $remainingService = Get-Service -Name $imageServiceName -ErrorAction SilentlyContinue
        if (!$remainingService) { break }
        Start-Sleep -Seconds 1
    } while ([DateTime]::UtcNow -lt $serviceDeadline)

    if (Get-Service -Name $imageServiceName -ErrorAction SilentlyContinue) {
        throw "Image-owned PostgreSQL service $imageServiceName is still registered after deletion."
    }
}

# Wait for PostgreSQL child processes to exit after stopping/removing the service.
$processDeadline = [DateTime]::UtcNow.AddSeconds(30)
do {
    $runningPostgres = @(Get-Process -Name postgres, pg_ctl -ErrorAction SilentlyContinue)
    if ($runningPostgres.Count -eq 0) { break }
    Start-Sleep -Seconds 1
} while ([DateTime]::UtcNow -lt $processDeadline)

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

$otherPostgresServices = @(Get-Service -ErrorAction SilentlyContinue | Where-Object {
    $_.Name -match '(?i)postgresql' -and $_.Name -ne $imageServiceName
})
if ($otherPostgresServices.Count -gt 0) {
    $names = ($otherPostgresServices | ForEach-Object { $_.Name }) -join ', '
    throw "Other PostgreSQL services exist on the runner; clean install cannot be guaranteed: $names"
}

# Hosted runners are disposable. Remove only this exact image-owned PG17
# directory after WinGet uninstall, service removal, process exit, and port checks.
if (Test-Path -LiteralPath $runnerPostgresRoot) {
    Remove-Item -LiteralPath $runnerPostgresRoot -Recurse -Force
}
if (Test-Path -LiteralPath $runnerPostgresRoot) {
    throw "The image PostgreSQL directory remains after cleanup: $runnerPostgresRoot"
}

$afterInventory = @(& $winget list --id PostgreSQL.PostgreSQL.17 --exact --source winget --accept-source-agreements --disable-interactivity 2>&1)
if (($afterInventory -join [Environment]::NewLine) -match '(?i)PostgreSQL\.PostgreSQL\.17') {
    throw 'WinGet still reports PostgreSQL 17 as installed after cleanup.'
}

Write-Host '[PASS] Hosted runner has no preinstalled PostgreSQL 17 package, service, process, install directory, or active listener.' -ForegroundColor Green
