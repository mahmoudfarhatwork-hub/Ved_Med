#requires -RunAsAdministrator
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$InstallRoot = Join-Path $env:ProgramData 'VetMed'
$ServerRoot = Join-Path $InstallRoot 'apps\server'
$ScriptsRoot = Join-Path $InstallRoot 'scripts'
. (Join-Path $ScriptsRoot 'load-server-env.ps1') -EnvFile 'apps/server/.env'
$DataRoot = if ($env:VETMED_DATA_DIR) { [IO.Path]::GetFullPath($env:VETMED_DATA_DIR) } else { Join-Path $InstallRoot 'data' }
$TokenFile = Join-Path $DataRoot 'server-migration-receiver.token'
$ClaimedTokenFile = $TokenFile + '.processing'
$PendingFile = Join-Path (Join-Path $DataRoot 'server-migration') 'pending-server-transfer.vmbak'
$TaskName = 'VetMed API'

if (Test-Path -LiteralPath $PendingFile -PathType Leaf) {
    throw 'A pending migration archive already exists. Do not reset the receiver; run complete-server-migration.ps1 to restore the verified archive.'
}
if (!(Test-Path -LiteralPath $ClaimedTokenFile -PathType Leaf)) {
    throw 'No interrupted receiver token claim was found. No files were changed.'
}
if (Test-Path -LiteralPath $TokenFile) {
    throw 'Both the active and processing token files exist. Refusing to overwrite or reconcile ambiguous receiver state.'
}

$bootstrap = Invoke-RestMethod -Uri 'https://vetmed.local:8765/api/bootstrap/status' -Method Get -TimeoutSec 8 -ErrorAction Stop
if ($bootstrap.available -ne $true) {
    throw 'Target first-admin setup is no longer available. Receiver recovery is disabled for an initialized clinic.'
}

$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction Stop
$wasEnabled = $task.State -ne 'Disabled'
$listeners = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
if ($task.State -in @('Running', 'Queued') -or $listeners.Count -gt 0) {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction Stop
}
$stopped = $false
for ($attempt = 1; $attempt -le 60; $attempt++) {
    $listeners = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
    if ($listeners.Count -eq 0) { $stopped = $true; break }
    Start-Sleep -Seconds 1
}
if (!$stopped) {
    throw 'The target API is still listening on TCP/8765. Stop it fully before recovering the claimed receiver token.'
}

Move-Item -LiteralPath $ClaimedTokenFile -Destination $TokenFile
$aclOutput = @(& icacls.exe $TokenFile /inheritance:r /grant:r '*S-1-5-18:F' '*S-1-5-32-544:F' '*S-1-5-19:M' 2>&1)
if ($LASTEXITCODE -ne 0) {
    Move-Item -LiteralPath $TokenFile -Destination $ClaimedTokenFile -Force -ErrorAction SilentlyContinue
    throw "Could not restore the receiver token ACL: $($aclOutput -join ' ')"
}

if ($wasEnabled) {
    Start-ScheduledTask -TaskName $TaskName
    $ready = $false
    for ($attempt = 1; $attempt -le 90; $attempt++) {
        try {
            $health = Invoke-RestMethod -Uri 'https://vetmed.local:8765/health/ready' -Method Get -TimeoutSec 4 -ErrorAction Stop
            if ($health.status -eq 'ready' -and $health.database -eq 'reachable' -and $health.storage -eq 'writable') {
                $ready = $true
                break
            }
        }
        catch { }
        Start-Sleep -Seconds 2
    }
    if (!$ready) {
        throw 'The receiver token was recovered but the API did not return to readiness. Keep the target offline and inspect the service logs.'
    }
}

Write-Host '[RECOVERED] The one-time receiver token is available again. No archive was staged and no clinic database was changed.' -ForegroundColor Green
if ($wasEnabled) {
    Write-Host 'Run send-server-migration.ps1 again using the same receiver token, target IP, CA code and backup passphrase.'
} else {
    Write-Host 'The Vet med API task was disabled before recovery and remains disabled.'
}
