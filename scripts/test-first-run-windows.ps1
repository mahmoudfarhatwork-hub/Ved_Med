#requires -RunAsAdministrator
[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$InstallerPath)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($env:OS -ne 'Windows_NT'){throw 'Windows runner required.'}
$InstallerPath=(Resolve-Path $InstallerPath).Path
$InstallDir=Join-Path $env:ProgramFiles 'Vet med'
$PackageRoot=Join-Path $InstallDir 'resources\server-package'
$SetupScript=Join-Path $PackageRoot 'scripts\first-run-local-server.ps1'
$PgBin=Join-Path $env:ProgramFiles 'PostgreSQL\17\bin'
$InitDb=Join-Path $PgBin 'initdb.exe'
$PgCtl=Join-Path $PgBin 'pg_ctl.exe'
$Psql=Join-Path $PgBin 'psql.exe'
$PgReady=Join-Path $PgBin 'pg_isready.exe'
$Service='VetMedPostgreSQL17'
$Port=55432
$Data=Join-Path $env:ProgramData 'VetMedPostgreSQL17-CI\data'
$Secrets=Join-Path $env:ProgramData 'VetMed\secrets'
$Secret=Join-Path $Secrets 'postgres-superuser.secret'
function Run([string]$Exe,[string[]]$ArgList){& $Exe @ArgList;if($LASTEXITCODE -ne 0){throw "Command failed: $Exe (exit $LASTEXITCODE)"}}
function Ready([int]$Seconds=120){
  $end=[DateTime]::UtcNow.AddSeconds($Seconds);$last='No response'
  while([DateTime]::UtcNow -lt $end){
    try{$r=Invoke-RestMethod 'https://vetmed.local:8765/health/ready' -TimeoutSec 5
      if($r.status -eq 'ready' -and $r.database -eq 'reachable' -and $r.storage_backend -eq 'local'){Write-Host '[PASS] HTTPS API readiness.' -ForegroundColor Green;return}
      $last="Unexpected readiness: $($r|ConvertTo-Json -Compress)"
    }catch{$last=$_.Exception.Message}
    Start-Sleep 2
  }
  throw "API readiness timeout: $last"
}
foreach($p in @($InitDb,$PgCtl,$Psql,$PgReady)){if(!(Test-Path $p -PathType Leaf)){throw "Missing PostgreSQL 17 tool: $p"}}
$v=(& $Psql --version).Trim()
if($LASTEXITCODE -ne 0 -or $v -notmatch '\(PostgreSQL\)\s+17\.'){throw "Wrong PostgreSQL version: $v"}
if(Get-Service $Service -ErrorAction SilentlyContinue){throw 'CI service already exists.'}
if(Test-Path $Data){throw 'CI PostgreSQL directory is not fresh.'}
New-Item -ItemType Directory -Force -Path (Split-Path $Data -Parent),$Secrets|Out-Null
$pw='VetMed-CI-'+[guid]::NewGuid().ToString('N')+'-P17!'
$pwFile=Join-Path $env:TEMP ([guid]::NewGuid().ToString('N')+'.txt')
try{[IO.File]::WriteAllText($pwFile,$pw,[Text.Encoding]::ASCII)
  Run $InitDb @('-D',$Data,'-U','postgres','--encoding=UTF8','--auth-local=scram-sha-256','--auth-host=scram-sha-256','--pwfile',$pwFile)
}finally{Remove-Item $pwFile -Force -ErrorAction SilentlyContinue}
[IO.File]::WriteAllText($Secret,$pw,[Text.Encoding]::ASCII)
& icacls.exe $Secret /inheritance:r /grant:r '*S-1-5-18:F' '*S-1-5-32-544:F'|Out-Null
if($LASTEXITCODE -ne 0){throw 'Could not protect CI secret file.'}
& icacls.exe $Data /grant '*S-1-5-20:(OI)(CI)F' /T /C|Out-Null
if($LASTEXITCODE -ne 0){throw 'Could not grant NetworkService access to database.'}
Run $PgCtl @('register','-N',$Service,'-D',$Data,'-U','NT AUTHORITY\NetworkService','-S','demand','-o',"-p $Port -h 127.0.0.1")
Start-Service $Service
$ok=$false
for($i=0;$i -lt 60;$i++){& $PgReady -h 127.0.0.1 -p $Port -U postgres -d postgres *> $null;if($LASTEXITCODE -eq 0){$ok=$true;break};Start-Sleep 2}
if(!$ok){throw 'Fresh PostgreSQL Windows service did not become ready.'}
if(Test-Path $InstallDir){throw 'App install directory is not clean.'}
$old=$env:VETMED_SKIP_SERVER_SETUP;$env:VETMED_SKIP_SERVER_SETUP='1'
try{$p=Start-Process $InstallerPath -ArgumentList '/S' -Wait -PassThru}
finally{if($null -eq $old){Remove-Item Env:VETMED_SKIP_SERVER_SETUP -ErrorAction SilentlyContinue}else{$env:VETMED_SKIP_SERVER_SETUP=$old}}
if($p.ExitCode -ne 0 -or !(Test-Path $SetupScript -PathType Leaf)){throw 'Installer did not install first-run setup payload.'}
$ps=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$args='-NoProfile -ExecutionPolicy Bypass -File "'+$SetupScript+'" -PackageRoot "'+$PackageRoot+'"'
$p=Start-Process $ps -ArgumentList $args -Wait -PassThru -NoNewWindow
if($p.ExitCode -ne 0){$log=Join-Path $env:ProgramData 'VetMed\setup.log';if(Test-Path $log){Get-Content $log -Tail 80};throw "First-run setup failed ($($p.ExitCode))."}
if((Get-Service $Service).Status -ne 'Running'){throw 'Vet med PostgreSQL service is stopped.'}
$t=Get-ScheduledTask 'VetMed API' -ErrorAction SilentlyContinue
if(!$t -or $t.Principal.UserId -notmatch 'LOCAL SERVICE|S-1-5-19'){throw 'API task missing or not LocalService.'}
Write-Host '[PASS] PostgreSQL service and least-privilege API task created.' -ForegroundColor Green
Ready
$env:PGPASSWORD=$pw
try{$head=(& $Psql -h 127.0.0.1 -p $Port -U postgres -d vetmed -tAc 'SELECT version_num FROM alembic_version').Trim()
  if($LASTEXITCODE -ne 0 -or $head -ne '0020_sync_transport'){throw "Unexpected migration head: $head"}
}finally{$env:PGPASSWORD=''}
Write-Host '[PASS] Fresh database migrated through 0020_sync_transport.' -ForegroundColor Green
Stop-ScheduledTask 'VetMed API' -ErrorAction SilentlyContinue
$stopped=$false
for($i=0;$i -lt 30;$i++){if((Get-ScheduledTask 'VetMed API').State -ne 'Running'){$stopped=$true;break};Start-Sleep 1}
if(!$stopped){throw 'API task did not stop for restart test.'}
Start-ScheduledTask 'VetMed API'
Ready
Write-Host '[PASS] First-run setup, PostgreSQL 17, migrations, HTTPS and task restart passed.' -ForegroundColor Green
