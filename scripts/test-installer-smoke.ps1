# Smoke-test the Windows NSIS installer on a clean GitHub Actions Windows runner.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$InstallerPath,
    [ValidateRange(3, 60)]
    [int]$LaunchWaitSeconds = 8
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Installer = (Resolve-Path -LiteralPath $InstallerPath).Path
$InstallDir = Join-Path $env:ProgramFiles 'Vet med'
$Uninstaller = Join-Path $InstallDir 'uninstall.exe'

if (Test-Path -LiteralPath $InstallDir) {
    throw "Expected a clean runner, but the install directory already exists: $InstallDir"
}

Write-Host "Installing silently: $Installer" -ForegroundColor Cyan
$previousSetupFlag = $env:VETMED_SKIP_SERVER_SETUP
$env:VETMED_SKIP_SERVER_SETUP = '1'
try {
    $InstallProcess = Start-Process -FilePath $Installer -ArgumentList '/S' -Wait -PassThru
}
finally {
    if ($null -eq $previousSetupFlag) { Remove-Item Env:VETMED_SKIP_SERVER_SETUP -ErrorAction SilentlyContinue }
    else { $env:VETMED_SKIP_SERVER_SETUP = $previousSetupFlag }
}
if ($InstallProcess.ExitCode -ne 0) {
    throw "NSIS installer failed with exit code $($InstallProcess.ExitCode)."
}
if (!(Test-Path -LiteralPath $InstallDir -PathType Container)) {
    throw "Installer exited successfully but the expected per-machine install directory was not created: $InstallDir"
}

# A successful EXE installation is not enough: the clinic server runtime must
# be included at the exact path consumed by the NSIS post-install hook.
$ServerPackage = Join-Path $InstallDir 'resources\server-package'
$RequiredPayload = @(
    'apps\server\app\main.py',
    'apps\server\migrations\versions\0014_invoice_inventory_posting.py',
    'apps\server\requirements.txt',
    'scripts\first-run-local-server.ps1',
    'scripts\install-api-task.ps1',
    'scripts\run-api-service.ps1',
    'scripts\join-clinic.ps1'
)
foreach ($RelativePath in $RequiredPayload) {
    $PayloadFile = Join-Path $ServerPackage $RelativePath
    if (!(Test-Path -LiteralPath $PayloadFile -PathType Leaf)) {
        throw "The Windows installer is missing a required automatic server setup file: $PayloadFile"
    }
}
Write-Host '[PASS] Bundled server runtime and migrations are present in the installed resources directory.' -ForegroundColor Green
if (!(Test-Path -LiteralPath $Uninstaller -PathType Leaf)) {
    throw "Installed uninstaller is missing: $Uninstaller"
}

# A marker in ProgramData must survive uninstall: clinic database/media are stored
# outside the app installation directory and must never be removed with the UI.
$PreservationDir = Join-Path $env:ProgramData 'VetMed'
New-Item -ItemType Directory -Force -Path $PreservationDir | Out-Null
$PreservationMarker = Join-Path $PreservationDir 'installer-smoke-preservation.txt'
Set-Content -LiteralPath $PreservationMarker -Value 'preserve' -Encoding ASCII

$Application = Get-ChildItem -LiteralPath $InstallDir -Filter '*.exe' -File |
    Where-Object { $_.Name -ine 'uninstall.exe' } |
    Select-Object -First 1
if (!$Application) {
    throw "No application executable was found in $InstallDir."
}
Write-Host "Installed application executable: $($Application.FullName)" -ForegroundColor Cyan

$AppProcess = Start-Process -FilePath $Application.FullName -PassThru
try {
    Start-Sleep -Seconds $LaunchWaitSeconds
    $AppProcess.Refresh()
    if ($AppProcess.HasExited) {
        throw "The installed desktop process exited during the $LaunchWaitSeconds-second launch smoke test (exit code $($AppProcess.ExitCode))."
    }
    Write-Host '[PASS] Installed desktop process remained running after launch.' -ForegroundColor Green
}
finally {
    $AppProcess.Refresh()
    if (!$AppProcess.HasExited) {
        Stop-Process -Id $AppProcess.Id -Force -ErrorAction SilentlyContinue
    }
}

Write-Host 'Uninstalling silently...' -ForegroundColor Cyan
$UninstallProcess = Start-Process -FilePath $Uninstaller -ArgumentList '/S' -Wait -PassThru
if ($UninstallProcess.ExitCode -ne 0) {
    throw "NSIS uninstaller failed with exit code $($UninstallProcess.ExitCode)."
}

$Deadline = [DateTime]::UtcNow.AddSeconds(30)
while ((Test-Path -LiteralPath $InstallDir) -and [DateTime]::UtcNow -lt $Deadline) {
    Start-Sleep -Seconds 1
}
if (Test-Path -LiteralPath $InstallDir) {
    throw "Uninstaller returned successfully but the install directory remains: $InstallDir"
}
if (!(Test-Path -LiteralPath $PreservationMarker -PathType Leaf)) {
    throw 'The uninstaller removed the ProgramData preservation marker. Clinic data must survive app removal.'
}
Remove-Item -LiteralPath $PreservationMarker -Force
Write-Host '[PASS] NSIS install, bundled server payload, launch, uninstall and data-preservation smoke tests completed.' -ForegroundColor Green
