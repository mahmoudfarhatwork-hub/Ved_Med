#requires -RunAsAdministrator
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InstallerPath
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

if ($env:OS -ne 'Windows_NT') {
    throw 'A clean Windows runner is required.'
}

$InstallerPath = (Resolve-Path -LiteralPath $InstallerPath).Path
$InstallDir = Join-Path $env:ProgramFiles 'Vet med'
$PackageRoot = Join-Path $InstallDir 'resources\server-package'
$SetupScript = Join-Path $PackageRoot 'scripts\first-run-local-server.ps1'
$ProgramDataRoot = Join-Path $env:ProgramData 'VetMed'
$SecretsRoot = Join-Path $ProgramDataRoot 'secrets'
$PostgresBin = Join-Path $env:ProgramFiles 'PostgreSQL\17\bin'
$Psql = Join-Path $PostgresBin 'psql.exe'
$PgReady = Join-Path $PostgresBin 'pg_isready.exe'
$PostgresServiceName = 'VetMedPostgreSQL17'
$PostgresPort = 55432
$ApiTaskName = 'VetMed API'
$ApiUrl = 'https://vetmed.local:8765/health/ready'

function Invoke-CheckedProcess {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string[]]$ArgumentList
    )
    & $FilePath @ArgumentList
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $FilePath (exit code $LASTEXITCODE)."
    }
}

function Wait-ForApi {
    param([int]$TimeoutSeconds = 180)
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    $lastError = 'No response'
    while ([DateTime]::UtcNow -lt $deadline) {
        try {
            $response = Invoke-RestMethod -Uri $ApiUrl -TimeoutSec 5
            if (
                $response.status -eq 'ready' -and
                $response.database -eq 'reachable' -and
                $response.storage_backend -eq 'local'
            ) {
                Write-Host '[PASS] Local HTTPS API readiness and PostgreSQL connectivity.' -ForegroundColor Green
                return
            }
            $lastError = "Unexpected readiness payload: $($response | ConvertTo-Json -Compress)"
        }
        catch {
            $lastError = $_.Exception.Message
        }
        Start-Sleep -Seconds 2
    }
    throw "Local API readiness failed after $TimeoutSeconds seconds: $lastError"
}

# Fail rather than silently reuse a pre-existing PostgreSQL service, database,
# app install, or clinic ProgramData. This makes this a real first-run test.
if (Get-Service -Name $PostgresServiceName -ErrorAction SilentlyContinue) {
    throw "The Windows runner is not clean: $PostgresServiceName already exists."
}
$otherPostgresServices = @(
    Get-Service -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match 'postgres|pgsql' -or $_.DisplayName -match 'PostgreSQL' }
)
if ($otherPostgresServices.Count -gt 0) {
    $names = ($otherPostgresServices | ForEach-Object { $_.Name }) -join ', '
    throw "The Windows runner already has PostgreSQL services ($names); refusing to reuse them."
}
foreach ($path in @($InstallDir, $ProgramDataRoot)) {
    if (Test-Path -LiteralPath $path) {
        throw "The Windows runner is not clean: $path already exists."
    }
}
$portProbe = New-Object System.Net.Sockets.TcpClient
try {
    $connect = $portProbe.BeginConnect('127.0.0.1', $PostgresPort, $null, $null)
    if ($connect.AsyncWaitHandle.WaitOne(1000) -and $portProbe.Connected) {
        throw "TCP port $PostgresPort is already occupied; refusing to change another service."
    }
}
finally {
    $portProbe.Dispose()
}
if (!(Get-Command winget.exe -ErrorAction SilentlyContinue)) {
    throw 'Windows App Installer (winget) is not available on this runner; the actual PostgreSQL first-run installer cannot be tested.'
}

Write-Host '[INFO] Installing the Vet med desktop payload without bypassing its first-run test script.' -ForegroundColor Cyan
$previousSkipFlag = $env:VETMED_SKIP_SERVER_SETUP
$env:VETMED_SKIP_SERVER_SETUP = '1'
try {
    $install = Start-Process -FilePath $InstallerPath -ArgumentList '/S' -Wait -PassThru
}
finally {
    if ($null -eq $previousSkipFlag) {
        Remove-Item Env:VETMED_SKIP_SERVER_SETUP -ErrorAction SilentlyContinue
    }
    else {
        $env:VETMED_SKIP_SERVER_SETUP = $previousSkipFlag
    }
}
if ($install.ExitCode -ne 0) {
    throw "Vet med NSIS installation failed with exit code $($install.ExitCode)."
}
if (!(Test-Path -LiteralPath $SetupScript -PathType Leaf)) {
    throw "Installer did not include the first-run provisioning script: $SetupScript"
}
Write-Host '[PASS] Desktop installer and server payload are present.' -ForegroundColor Green

# Unlike the previous test, do not initialize/register a hand-made PostgreSQL
# cluster. Let the shipped first-run setup install PostgreSQL 17 through WinGet.
$PowerShellExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$setupArgs = @(
    '-NoProfile',
    '-NonInteractive',
    '-ExecutionPolicy', 'Bypass',
    '-File', $SetupScript,
    '-PackageRoot', $PackageRoot
)
Write-Host '[INFO] Running the actual clean-machine PostgreSQL/API first-run provisioning flow.' -ForegroundColor Cyan
$setup = Start-Process -FilePath $PowerShellExe -ArgumentList $setupArgs -Wait -PassThru -NoNewWindow
if ($setup.ExitCode -ne 0) {
    $log = Join-Path $ProgramDataRoot 'setup.log'
    if (Test-Path -LiteralPath $log) {
        Get-Content -LiteralPath $log -Tail 120
    }
    throw "First-run provisioning failed with exit code $($setup.ExitCode)."
}

$service = Get-Service -Name $PostgresServiceName -ErrorAction Stop
if ($service.Status -ne 'Running') {
    throw "The provisioned PostgreSQL service is not running: $($service.Status)."
}
if (!(Test-Path -LiteralPath $Psql -PathType Leaf) -or !(Test-Path -LiteralPath $PgReady -PathType Leaf)) {
    throw 'The real first-run path did not install PostgreSQL command-line tools.'
}
$psqlVersion = (& $Psql --version).Trim()
if ($LASTEXITCODE -ne 0 -or $psqlVersion -notmatch '\(PostgreSQL\)\s+17\.') {
    throw "Expected PostgreSQL 17 client tools; detected: $psqlVersion"
}
Write-Host '[PASS] WinGet installed PostgreSQL 17 and the dedicated service started.' -ForegroundColor Green

$superSecretFile = Join-Path $SecretsRoot 'postgres-superuser.secret'
$runtimeSecretFile = Join-Path $SecretsRoot 'database-runtime.secret'
foreach ($secretFile in @($superSecretFile, $runtimeSecretFile)) {
    if (!(Test-Path -LiteralPath $secretFile -PathType Leaf)) {
        throw "First-run provisioning did not create a protected credential file: $secretFile"
    }
}
$superPassword = (Get-Content -LiteralPath $superSecretFile -Raw).Trim()
$runtimePassword = (Get-Content -LiteralPath $runtimeSecretFile -Raw).Trim()
if (!$superPassword -or !$runtimePassword) {
    throw 'A provisioned PostgreSQL credential file is empty.'
}

$env:PGPASSWORD = $superPassword
try {
    $serverVersion = (& $Psql -h 127.0.0.1 -p $PostgresPort -U postgres -d postgres -tAc 'SHOW server_version_num').Trim()
    if ($LASTEXITCODE -ne 0 -or [int]$serverVersion -lt 170000 -or [int]$serverVersion -ge 180000) {
        throw "Expected a PostgreSQL 17 server; server_version_num was '$serverVersion'."
    }
    $migrationHead = (& $Psql -h 127.0.0.1 -p $PostgresPort -U postgres -d vetmed -tAc 'SELECT version_num FROM alembic_version').Trim()
    if ($LASTEXITCODE -ne 0 -or $migrationHead -ne '0020_sync_transport') {
        throw "Fresh clinic database did not reach migration 0020_sync_transport (found '$migrationHead')."
    }
    $databaseOwner = (& $Psql -h 127.0.0.1 -p $PostgresPort -U postgres -d postgres -tAc "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = 'vetmed'").Trim()
    if ($LASTEXITCODE -ne 0 -or $databaseOwner -cne 'vetmed') {
        throw "Vet med database owner is not the dedicated migration role (found '$databaseOwner')."
    }
}
finally {
    $env:PGPASSWORD = ''
}
Write-Host '[PASS] PostgreSQL 17 database is fresh, migration-complete, and owned by the migration role.' -ForegroundColor Green

# Verify the API uses the restricted runtime database role, not the migration
# or superuser credential, and cannot create schema objects.
$env:PGPASSWORD = $runtimePassword
try {
    $runtimeUser = (& $Psql -h 127.0.0.1 -p $PostgresPort -U vetmed_app -d vetmed -tAc 'SELECT current_user').Trim()
    if ($LASTEXITCODE -ne 0 -or $runtimeUser -cne 'vetmed_app') {
        throw 'The least-privilege Vet med runtime database account could not connect.'
    }
    $canCreate = (& $Psql -h 127.0.0.1 -p $PostgresPort -U vetmed_app -d vetmed -tAc "SELECT has_schema_privilege(current_user, 'public', 'CREATE')").Trim()
    if ($LASTEXITCODE -ne 0 -or $canCreate -cne 'f') {
        throw 'The runtime database account unexpectedly has CREATE privileges on public.'
    }
}
finally {
    $env:PGPASSWORD = ''
}
Write-Host '[PASS] Runtime database identity is vetmed_app and schema DDL is denied.' -ForegroundColor Green

$task = Get-ScheduledTask -TaskName $ApiTaskName -ErrorAction SilentlyContinue
if (!$task) {
    throw 'The first-run flow did not register the VetMed API scheduled task.'
}
if ($task.Principal.UserId -notmatch 'LOCAL SERVICE|S-1-5-19') {
    throw "VetMed API task is not running as LocalService (found '$($task.Principal.UserId)')."
}
if (@($task.Triggers).Count -lt 1) {
    throw 'VetMed API task has no Windows startup trigger.'
}
if ($task.Settings.RestartCount -lt 1) {
    throw 'VetMed API task does not have automatic restart recovery configured.'
}
Write-Host '[PASS] API task uses LocalService, starts with Windows, and has recovery retries.' -ForegroundColor Green

Wait-ForApi

# Exercise service recovery without rebooting or destroying the hosted runner:
# stop/start the actual PostgreSQL Windows service, then restart the API task.
Stop-ScheduledTask -TaskName $ApiTaskName -ErrorAction SilentlyContinue
$deadline = [DateTime]::UtcNow.AddSeconds(30)
do {
    $task = Get-ScheduledTask -TaskName $ApiTaskName
    if ($task.State -ne 'Running') { break }
    Start-Sleep -Seconds 1
} while ([DateTime]::UtcNow -lt $deadline)
if ((Get-ScheduledTask -TaskName $ApiTaskName).State -eq 'Running') {
    throw 'VetMed API task did not stop for the recovery test.'
}
Stop-Service -Name $PostgresServiceName
$stopped = (Get-Service -Name $PostgresServiceName).Status -eq 'Stopped'
if (!$stopped) {
    throw 'PostgreSQL Windows service did not stop.'
}
Start-Service -Name $PostgresServiceName
$deadline = [DateTime]::UtcNow.AddSeconds(120)
$dbReady = $false
while ([DateTime]::UtcNow -lt $deadline) {
    & $PgReady -h 127.0.0.1 -p $PostgresPort -U postgres -d vetmed *> $null
    if ($LASTEXITCODE -eq 0) {
        $dbReady = $true
        break
    }
    Start-Sleep -Seconds 2
}
if (!$dbReady) {
    throw 'PostgreSQL did not recover after its Windows service restart.'
}
Start-ScheduledTask -TaskName $ApiTaskName
Wait-ForApi
Write-Host '[PASS] PostgreSQL and API both recovered after service restart.' -ForegroundColor Green
Write-Host '[PASS] Clean Windows first-run installed PostgreSQL 17, configured the API, migrated the database, enforced DB roles, configured TLS, and passed readiness.' -ForegroundColor Green
Write-Host '[LIMIT] This runner validates a clean provision and service restart, not a full Windows OS reboot or a physical multi-PC clinic LAN.' -ForegroundColor Yellow
