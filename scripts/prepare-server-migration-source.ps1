#requires -RunAsAdministrator
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$InstallRoot = Join-Path $env:ProgramData 'VetMed'
$ServerRoot = Join-Path $InstallRoot 'apps\server'
$ScriptsRoot = Join-Path $InstallRoot 'scripts'
$EnvFile = 'apps/server/.env'
$Python = Join-Path $ServerRoot '.venv\Scripts\python.exe'
$TaskName = 'VetMed API'
$ListenerPort = 8765

if (!(Test-Path -LiteralPath $Python -PathType Leaf)) { throw "Vet med Python runtime is missing: $Python" }
. (Join-Path $ScriptsRoot 'load-server-env.ps1') -EnvFile $EnvFile
if (!$env:VETMED_DATABASE_URL -or !$env:VETMED_DATABASE_URL.StartsWith('postgresql')) {
    throw 'Final clinic migration requires the production PostgreSQL connection URL.'
}
$dataRoot = if ($env:VETMED_DATA_DIR) { [IO.Path]::GetFullPath($env:VETMED_DATA_DIR) } else { Join-Path $ServerRoot 'data' }
$outbox = Join-Path $dataRoot 'server-migration-outbox'
$postgresBin = Join-Path $env:ProgramFiles 'VetMedPostgreSQL17\bin'
if (Test-Path -LiteralPath $postgresBin) { $env:Path = $postgresBin + ';' + $env:Path }

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if (!$task) { throw 'Vet med API scheduled task was not found. Refusing to snapshot an unverified server.' }
$wasRunning = $task.State -in @('Running', 'Queued')
$sourceWasReady = $false
$disabledByThisRun = $false
try {
    $health = Invoke-RestMethod -Uri 'https://vetmed.local:8765/health/ready' -Method Get -TimeoutSec 10 -ErrorAction Stop
    if ($health.status -ne 'ready' -or $health.database -ne 'reachable' -or $health.storage -ne 'writable') {
        throw 'The source API did not report full readiness. Resolve health issues before migration.'
    }
    $sourceWasReady = $true

    $existingListeners = @(Get-NetTCPConnection -LocalPort $ListenerPort -State Listen -ErrorAction SilentlyContinue)
    if ($wasRunning -or $existingListeners.Count -gt 0) {
        Write-Host '[Vet med] Stopping the source API to freeze clinic writes...' -ForegroundColor Cyan
        Stop-ScheduledTask -TaskName $TaskName
    }
    $stopped = $false
    for ($attempt = 1; $attempt -le 60; $attempt++) {
        $listeners = @(Get-NetTCPConnection -LocalPort $ListenerPort -State Listen -ErrorAction SilentlyContinue)
        if ($listeners.Count -eq 0) { $stopped = $true; break }
        Start-Sleep -Seconds 1
    }
    if (!$stopped) {
        $owners = (@(Get-NetTCPConnection -LocalPort $ListenerPort -State Listen -ErrorAction SilentlyContinue) | Select-Object -ExpandProperty OwningProcess -Unique) -join ', '
        throw "Source API still has a listener on TCP/$ListenerPort (PID: $owners). No final backup was created."
    }

    New-Item -ItemType Directory -Force -Path $outbox | Out-Null
    Write-Host '[Vet med] Creating the final encrypted PostgreSQL + attachments snapshot...' -ForegroundColor Cyan
    Set-Location $ServerRoot
    & $Python -m app.backup_tool create --destination $outbox
    if ($LASTEXITCODE -ne 0) { throw "Encrypted migration snapshot failed (exit code $LASTEXITCODE)." }

    $backup = Get-ChildItem -LiteralPath $outbox -Filter 'VetMed_*.vmbak' -File |
        Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
    if (!$backup) { throw 'The backup tool returned success but no encrypted migration archive was found.' }
    $hash = (Get-FileHash -LiteralPath $backup.FullName -Algorithm SHA256).Hash.ToLowerInvariant()

    # Keep the old API disabled after a final snapshot so a reboot cannot
    # accidentally bring the old host back online and create two primaries.
    Disable-ScheduledTask -TaskName $TaskName -ErrorAction Stop | Out-Null
    $disabledByThisRun = $true

    Write-Host ''
    Write-Host '[FINAL SNAPSHOT READY]' -ForegroundColor Green
    Write-Host "Archive: $($backup.FullName)"
    Write-Host "Size: $($backup.Length) bytes"
    Write-Host "SHA-256: $hash"
    Write-Host 'Source API is stopped and its scheduled task is disabled. Keep this PC offline as a clinic host until the target is restored and the old PC is joined as a client.'
    Write-Host 'To abort before cutover: Enable-ScheduledTask -TaskName "VetMed API"; Start-ScheduledTask -TaskName "VetMed API".'
}
catch {
    if ($sourceWasReady -and !$disabledByThisRun) {
        try { Enable-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue | Out-Null; Start-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch { }
    }
    throw
}
