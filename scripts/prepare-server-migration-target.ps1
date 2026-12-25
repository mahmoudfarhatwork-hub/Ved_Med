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
$Python = Join-Path $ServerRoot '.venv\Scripts\python.exe'
$TokenFile = Join-Path $DataRoot 'server-migration-receiver.token'
$PendingFile = Join-Path $DataRoot 'server-migration\pending-server-transfer.vmbak'
$CaFile = Join-Path $ServerRoot 'certs\vetmed-root-ca.crt.pem'

foreach ($path in @($Python, $CaFile)) {
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Vet med target server is not installed or its TLS files are missing: $path"
    }
}
if (Test-Path -LiteralPath $TokenFile) {
    throw 'A migration receiver token already exists. Do not overwrite or reissue it; complete or securely remove the prior preparation first.'
}
if (Test-Path -LiteralPath ($TokenFile + '.processing')) {
    throw 'A migration receiver token is currently claimed or was left processing after interruption. Do not create a second token; inspect the pending archive and use recover-server-migration-receiver.ps1 if no archive was staged.'
}
if (Test-Path -LiteralPath $PendingFile) {
    throw 'A migration package is already staged on this target. Complete or inspect it before preparing another transfer.'
}

try {
    $health = Invoke-RestMethod -Uri 'https://vetmed.local:8765/health/ready' -Method Get -TimeoutSec 10 -ErrorAction Stop
    if ($health.status -ne 'ready' -or $health.database -ne 'reachable' -or $health.storage -ne 'writable') {
        throw 'The target API did not report database and storage readiness.'
    }
    $bootstrap = Invoke-RestMethod -Uri 'https://vetmed.local:8765/api/bootstrap/status' -Method Get -TimeoutSec 10 -ErrorAction Stop
    if ($bootstrap.available -ne $true) {
        throw 'This target already has a first administrator. Refusing to receive a migration into an initialized clinic.'
    }
}
catch {
    throw "The target must be a healthy, freshly installed Vet med server with first-admin setup still available. $($_.Exception.Message)"
}

New-Item -ItemType Directory -Force -Path $DataRoot | Out-Null
$random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $bytes = New-Object byte[] 48
    $random.GetBytes($bytes)
    $token = ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}
finally {
    $random.Dispose()
}
$stream = $null
try {
    $stream = [System.IO.File]::Open($TokenFile, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    $tokenBytes = [System.Text.Encoding]::ASCII.GetBytes($token)
    $stream.Write($tokenBytes, 0, $tokenBytes.Length)
    $stream.Flush($true)
}
finally {
    if ($stream) { $stream.Dispose() }
}

# Only SYSTEM, Administrators and the API's LocalService identity may access
# the one-time token. LocalService needs Modify to atomically claim and consume it.
$aclOutput = @(& icacls.exe $TokenFile /inheritance:r /grant:r '*S-1-5-18:F' '*S-1-5-32-544:F' '*S-1-5-19:M' 2>&1)
if ($LASTEXITCODE -ne 0) {
    Remove-Item -LiteralPath $TokenFile -Force -ErrorAction SilentlyContinue
    throw "Could not secure migration receiver token permissions: $($aclOutput -join ' ')"
}

$pinOutput = @(& $Python -c "from pathlib import Path; import hashlib; from cryptography import x509; from cryptography.hazmat.primitives.serialization import Encoding; p=Path(r'$CaFile'); c=x509.load_pem_x509_certificate(p.read_bytes()); print(hashlib.sha256(c.public_bytes(Encoding.DER)).hexdigest()[-16:].upper())")
if ($LASTEXITCODE -ne 0 -or $pinOutput.Count -eq 0) {
    Remove-Item -LiteralPath $TokenFile -Force -ErrorAction SilentlyContinue
    throw 'Could not calculate the target TLS CA verification code.'
}
$pin = ([string]$pinOutput[-1]).Trim().ToUpperInvariant()
if ($pin -notmatch '^[0-9A-F]{16}$') {
    Remove-Item -LiteralPath $TokenFile -Force -ErrorAction SilentlyContinue
    throw 'The calculated TLS CA verification code is invalid.'
}

Write-Host ''
Write-Host '[READY] Target server is prepared to receive one encrypted migration archive.' -ForegroundColor Green
Write-Host "Target TLS CA verification code: $pin" -ForegroundColor Yellow
Write-Host 'One-time receiver token (shown only once; keep it private):' -ForegroundColor Yellow
Write-Host $token
Write-Host ''
Write-Host 'Next: run send-server-migration.ps1 on the old server using its final encrypted backup and this target IP/token/pin.'
Write-Host 'This step only receives and verifies the archive. It does not restore the database or enable client cutover.'
