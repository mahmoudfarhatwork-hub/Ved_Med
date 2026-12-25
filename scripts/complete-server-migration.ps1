#requires -RunAsAdministrator
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$InstallRoot = Join-Path $env:ProgramData 'VetMed'
$ScriptsRoot = Join-Path $InstallRoot 'scripts'
$ServerRoot = Join-Path $InstallRoot 'apps\server'
. (Join-Path $ScriptsRoot 'load-server-env.ps1') -EnvFile 'apps/server/.env'
$DataRoot = if ($env:VETMED_DATA_DIR) { [IO.Path]::GetFullPath($env:VETMED_DATA_DIR) } else { Join-Path $InstallRoot 'data' }
$Pending = Join-Path $DataRoot 'server-migration\pending-server-transfer.vmbak'
$TaskName = 'VetMed API'
$RestoreScript = Join-Path $ScriptsRoot 'restore-backup.ps1'

if (!(Test-Path -LiteralPath $Pending -PathType Leaf)) {
    throw "No verified pending migration archive exists: $Pending"
}
if (!(Test-Path -LiteralPath $RestoreScript -PathType Leaf)) {
    throw "The offline restore script is missing: $RestoreScript"
}

# A target that has already been bootstrapped or used as a clinic must never
# receive destructive restore from a migration workflow.
try {
    $bootstrap = Invoke-RestMethod -Uri 'https://vetmed.local:8765/api/bootstrap/status' -Method Get -TimeoutSec 8 -ErrorAction Stop
    if ($bootstrap.available -ne $true) {
        throw 'First-admin setup is no longer available on this target.'
    }
}
catch {
    throw "Target preflight failed. The migration was not applied. $($_.Exception.Message)"
}

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
$completed = $false
try {
    Disable-ScheduledTask -TaskName $TaskName | Out-Null
    $existingListeners = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
    if ($task.State -in @('Running', 'Queued') -or $existingListeners.Count -gt 0) {
        Stop-ScheduledTask -TaskName $TaskName
    }

    $apiStopped = $false
    for ($attempt = 1; $attempt -le 60; $attempt++) {
        $listeners = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
        if ($listeners.Count -eq 0) { $apiStopped = $true; break }
        Start-Sleep -Seconds 1
    }
    if (!$apiStopped) {
        $owners = (@(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) | Select-Object -ExpandProperty OwningProcess -Unique) -join ', '
        throw "Target API is still listening on TCP/8765 (PID: $owners). No restore was started."
    }

    Write-Host '[Vet med] Applying the verified migration archive while the target API is offline...' -ForegroundColor Cyan
    & $RestoreScript -File $Pending -ConfirmDestructive
    if ($LASTEXITCODE -ne 0) {
        throw "Offline restore failed (exit code $LASTEXITCODE). Keep the target API disabled and retain the archive for recovery."
    }

    # Restored databases can be from an older clinic build. Apply forward-only
    # Alembic migrations with the protected owner credential before API startup.
    $Python = Join-Path $ServerRoot '.venv\Scripts\python.exe'
    $MigrationSecretFile = Join-Path (Join-Path $InstallRoot 'secrets') 'database-migration-url.secret'
    if (!(Test-Path -LiteralPath $MigrationSecretFile -PathType Leaf)) {
        throw 'The protected database migration credential is missing. The restored target remains offline.'
    }
    $MigrationUrl = (Get-Content -LiteralPath $MigrationSecretFile -Raw).Trim()
    if (!$MigrationUrl.StartsWith('postgresql')) {
        throw 'The protected database migration credential is invalid. The restored target remains offline.'
    }
    $PreviousMigrationUrl = $env:VETMED_MIGRATION_DATABASE_URL
    try {
        $env:VETMED_MIGRATION_DATABASE_URL = $MigrationUrl
        Push-Location $ServerRoot
        try {
            & $Python -m alembic upgrade head
            if ($LASTEXITCODE -ne 0) {
                throw 'Forward database migrations failed. Keep the target API disabled and retain the encrypted archive.'
            }
        }
        finally {
            Pop-Location
        }
    }
    finally {
        $env:VETMED_MIGRATION_DATABASE_URL = $PreviousMigrationUrl
        $MigrationUrl = $null
    }

    Enable-ScheduledTask -TaskName $TaskName | Out-Null
    Start-ScheduledTask -TaskName $TaskName
    $ready = $false
    $lastError = 'API did not report ready.'
    for ($attempt = 1; $attempt -le 180; $attempt++) {
        try {
            $health = Invoke-RestMethod -Uri 'https://vetmed.local:8765/health/ready' -Method Get -TimeoutSec 4 -ErrorAction Stop
            if ($health.status -eq 'ready' -and $health.database -eq 'reachable' -and $health.storage -eq 'writable') {
                $ready = $true
                break
            }
            $lastError = 'API returned an incomplete readiness response.'
        }
        catch { $lastError = $_.Exception.Message }
        Start-Sleep -Seconds 2
    }
    if (!$ready) {
        Disable-ScheduledTask -TaskName $TaskName | Out-Null
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        throw "Restored target did not pass readiness. The API was disabled again; keep the encrypted archive. Details: $lastError"
    }

    $postRestoreBootstrap = Invoke-RestMethod -Uri 'https://vetmed.local:8765/api/bootstrap/status' -Method Get -TimeoutSec 10 -ErrorAction Stop
    if ($postRestoreBootstrap.available -eq $true) {
        Disable-ScheduledTask -TaskName $TaskName | Out-Null
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        throw 'Database restored but no first administrator was found. API was disabled; investigate before client cutover.'
    }

    $completedDirectory = Join-Path (Split-Path -Parent $Pending) 'completed'
    New-Item -ItemType Directory -Force -Path $completedDirectory | Out-Null
    $completedPath = Join-Path $completedDirectory ([IO.Path]::GetFileNameWithoutExtension($Pending) + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.vmbak')
    Move-Item -LiteralPath $Pending -Destination $completedPath
    $completed = $true

    Write-Host ''
    Write-Host '[TARGET SERVER READY]' -ForegroundColor Green
    Write-Host 'The migrated PostgreSQL database and attachment store are restored and the target API passed readiness.'
    Write-Host "Encrypted recovery archive retained at: $completedPath"
    Write-Host 'Next: on the old server PC, use demote-old-server-to-client.ps1 with the new target join ZIP. Do not re-enable the old API.'
}
catch {
    if (!$completed) {
        Write-Warning 'Migration did not reach the verified-ready state. The archive has not been deleted. Keep the old source host stopped; do not reconnect clinic workstations until recovery is resolved.'
    }
    throw
}
