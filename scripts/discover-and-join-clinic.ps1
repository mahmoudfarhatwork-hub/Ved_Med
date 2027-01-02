#requires -RunAsAdministrator
[CmdletBinding()]
param([ValidateRange(1, 30)][int]$TimeoutSeconds = 6)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Protocol = 'vetmed-clinic-discovery'
$DiscoveryPort = 8766
$existingApiTask = Get-ScheduledTask -TaskName 'VetMed API' -ErrorAction SilentlyContinue
$existingApiListener = @(Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue)
if ($existingApiTask -and $existingApiListener.Count -gt 0) {
    try {
        $localHealth = Invoke-RestMethod -Uri 'https://vetmed.local:8765/health/ready' -TimeoutSec 5 -ErrorAction Stop
        if ($localHealth.status -eq 'ready' -and $localHealth.database -eq 'reachable' -and $localHealth.storage -eq 'writable') {
            Write-Host '[EXISTING SERVER] This PC already hosts a healthy Vet med clinic. Keeping the current server and database; no migration or first-run setup will run.' -ForegroundColor Green
            exit 0
        }
        throw 'The local Vet med API returned an unexpected readiness response.'
    }
    catch {
        throw "This PC already has the VetMed API scheduled task and a listener on port 8765, but the server is not healthy. Refusing to create or join another clinic server. Repair the existing host first. Details: $($_.Exception.Message)"
    }
}
if ($existingApiTask -and $existingApiListener.Count -eq 0) {
    throw 'A VetMed API scheduled task already exists on this PC but is not listening on port 8765. Refusing first-run setup to protect the existing clinic data. Repair or inspect the current server first.'
}
$privateProfiles = @(Get-NetConnectionProfile -ErrorAction Stop | Where-Object { $_.NetworkCategory -eq 'Private' })
if ($privateProfiles.Count -eq 0) { throw 'No Private network profile is active. Set the clinic Ethernet/Wi-Fi network to Private before discovering or joining a clinic.' }

function Get-BroadcastAddress {
    param([string]$Address, [int]$PrefixLength)
    $bytes = [System.Net.IPAddress]::Parse($Address).GetAddressBytes()
    for ($index = 0; $index -lt 4; $index++) {
        $remaining = $PrefixLength - ($index * 8)
        $bits = [Math]::Max(0, [Math]::Min(8, $remaining))
        $mask = if ($bits -eq 0) { 0 } elseif ($bits -eq 8) { 255 } else { [int](256 - [Math]::Pow(2, 8 - $bits)) }
        $bytes[$index] = [byte](($bytes[$index] -band $mask) -bor (255 -bxor $mask))
    }
    return ([System.Net.IPAddress]::new($bytes)).ToString()
}
function Test-IPv4InSubnet {
    param([string]$Candidate, [string]$NetworkAddress, [int]$PrefixLength)
    $candidateBytes = [System.Net.IPAddress]::Parse($Candidate).GetAddressBytes()
    $networkBytes = [System.Net.IPAddress]::Parse($NetworkAddress).GetAddressBytes()
    for ($index = 0; $index -lt 4; $index++) {
        $remaining = $PrefixLength - ($index * 8)
        $bits = [Math]::Max(0, [Math]::Min(8, $remaining))
        if ($bits -eq 0) { continue }
        $mask = if ($bits -eq 8) { 255 } else { [int](256 - [Math]::Pow(2, 8 - $bits)) }
        if (($candidateBytes[$index] -band $mask) -ne ($networkBytes[$index] -band $mask)) { return $false }
    }
    return $true
}

$localAddresses = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop |
    Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and $_.AddressState -eq 'Preferred' } |
    ForEach-Object { [string]$_.IPAddress })
$networks = @()
foreach ($profile in $privateProfiles) {
    $adapter = Get-NetAdapter -InterfaceIndex $profile.InterfaceIndex -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } | Select-Object -First 1
    if (!$adapter) { continue }
    $metricInfo = Get-NetIPInterface -InterfaceIndex $profile.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object -First 1
    $metric = if ($metricInfo) { [int]$metricInfo.InterfaceMetric } else { 9999 }
    $addresses = @(Get-NetIPAddress -InterfaceIndex $profile.InterfaceIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.AddressState -eq 'Preferred' -and $_.PrefixLength -ge 1 -and $_.PrefixLength -le 30 -and $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' })
    foreach ($address in $addresses) {
        $networks += [pscustomobject]@{Address=[string]$address.IPAddress;PrefixLength=[int]$address.PrefixLength;Broadcast=(Get-BroadcastAddress -Address ([string]$address.IPAddress) -PrefixLength ([int]$address.PrefixLength));Metric=$metric}
    }
}
if ($networks.Count -eq 0) { throw 'No usable IPv4 subnet was found on an active Private adapter. No server setup was started.' }

$responders = New-Object 'System.Collections.Generic.List[object]'
$sentAnyProbe = $false
$invalidResponder = $false
$random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
try {
    foreach ($network in $networks) {
        $nonceBytes = New-Object byte[] 16
        $random.GetBytes($nonceBytes)
        $nonce = ([BitConverter]::ToString($nonceBytes)).Replace('-', '').ToLowerInvariant()
        $probe = [ordered]@{protocol=$Protocol;version=1;type='probe';nonce=$nonce} | ConvertTo-Json -Compress
        $probeBytes = [Text.Encoding]::UTF8.GetBytes($probe)
        $udp = [System.Net.Sockets.UdpClient]::new()
        try {
            $udp.EnableBroadcast = $true
            $udp.Client.Bind([System.Net.IPEndPoint]::new([System.Net.IPAddress]::Parse($network.Address), 0))
            $udp.Client.ReceiveTimeout = 200
            [void]$udp.Send($probeBytes, $probeBytes.Length, $network.Broadcast, $DiscoveryPort)
            $sentAnyProbe = $true
            $scanMilliseconds = [int]([Math]::Max(700, [Math]::Min(1800, (($TimeoutSeconds * 1000) / $networks.Count))))
            $deadline = [DateTime]::UtcNow.AddMilliseconds($scanMilliseconds)
            $nextSend = [DateTime]::UtcNow.AddMilliseconds(350)
            while ([DateTime]::UtcNow -lt $deadline) {
                if ([DateTime]::UtcNow -ge $nextSend) {
                    [void]$udp.Send($probeBytes, $probeBytes.Length, $network.Broadcast, $DiscoveryPort)
                    $nextSend = [DateTime]::UtcNow.AddMilliseconds(350)
                }
                try {
                    $remote = [System.Net.IPEndPoint]::new([System.Net.IPAddress]::Any, 0)
                    $responseBytes = $udp.Receive([ref]$remote)
                } catch [System.Net.Sockets.SocketException] {
                    if ($_.Exception.SocketErrorCode -eq [System.Net.Sockets.SocketError]::TimedOut) { continue }
                    throw
                }
                if ($responseBytes.Length -gt 16384 -or $remote.Address.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) { continue }
                $serverIp = $remote.Address.ToString()
                if (!(Test-IPv4InSubnet -Candidate $serverIp -NetworkAddress $network.Address -PrefixLength $network.PrefixLength)) { continue }
                try { $response = [Text.Encoding]::UTF8.GetString($responseBytes) | ConvertFrom-Json -ErrorAction Stop } catch { continue }
                if ($response.protocol -cne $Protocol -or $response.version -ne 1 -or $response.type -cne 'response' -or $response.nonce -cne $nonce) { continue }
                try {
                    if ($response.hostname -cne 'vetmed.local') { throw 'Unsupported clinic hostname.' }
                    $apiPort = 0
                    if (![int]::TryParse([string]$response.api_port, [ref]$apiPort) -or $apiPort -lt 1 -or $apiPort -gt 65535) { throw 'Invalid API port.' }
                    if ([string]$response.ca_certificate -notmatch '^[A-Za-z0-9+/=]+$') { throw 'Invalid CA certificate encoding.' }
                    $caBytes = [Convert]::FromBase64String([string]$response.ca_certificate)
                    if ($caBytes.Length -lt 128 -or $caBytes.Length -gt 8192) { throw 'Unsupported CA certificate size.' }
                    $sha = [System.Security.Cryptography.SHA256]::Create()
                    try { $computedHash = ([BitConverter]::ToString($sha.ComputeHash($caBytes))).Replace('-', '').ToUpperInvariant() } finally { $sha.Dispose() }
                    if ($computedHash -cne ([string]$response.ca_sha256).ToUpperInvariant()) { throw 'CA certificate fingerprint mismatch.' }
                    $certificate = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new([byte[]]$caBytes)
                    try {
                        $constraints = $certificate.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.19' } | Select-Object -First 1
                        if (!$constraints -or -not ([System.Security.Cryptography.X509Certificates.X509BasicConstraintsExtension]$constraints).CertificateAuthority) { throw 'The discovered certificate is not a certificate authority.' }
                        if ($certificate.HasPrivateKey -or $certificate.NotAfter.ToUniversalTime() -le [DateTime]::UtcNow) { throw 'The discovered CA certificate is invalid or expired.' }
                    } finally { $certificate.Dispose() }
                } catch {
                    $invalidResponder = $true
                    Write-Warning "A Vet med discovery responder sent invalid clinic metadata: $($_.Exception.Message)"
                    continue
                }
                if ($serverIp -in $localAddresses) { continue }
                $responders.Add([pscustomobject]@{ServerIp=$serverIp;ApiPort=$apiPort;CaBytes=[byte[]]$caBytes;CaSha256=$computedHash;Metric=$network.Metric})
            }
        } finally { $udp.Dispose() }
    }
} finally { $random.Dispose() }

if ($invalidResponder) { throw 'Clinic discovery received invalid metadata. Refusing to create or join a server automatically.' }
if (!$sentAnyProbe) { throw 'Vet med could not send a LAN discovery probe. Check the Private adapter and Windows firewall; no new clinic server was created.' }
if ($responders.Count -eq 0) { Write-Host '[NO SERVER] No other Vet med server replied to the local-network discovery probes.' -ForegroundColor Yellow; exit 10 }
$uniqueClinicIds = @($responders | Select-Object -ExpandProperty CaSha256 -Unique)
if ($uniqueClinicIds.Count -gt 1) { throw 'More than one independent Vet med clinic server was discovered on the connected Private networks. Choose the correct clinic manually; no connection settings were changed.' }
$selected = $responders | Sort-Object Metric | Select-Object -First 1
$joinScript = Join-Path $PSScriptRoot 'join-clinic.ps1'
if (!(Test-Path -LiteralPath $joinScript -PathType Leaf)) { throw "The verified clinic join script is missing: $joinScript" }
$temporaryRoot = Join-Path $env:TEMP ('VetMed-Auto-Join-' + [guid]::NewGuid().ToString('N'))
$sourceDirectory = Join-Path $temporaryRoot 'source'
New-Item -ItemType Directory -Force -Path $sourceDirectory | Out-Null
try {
    [IO.File]::WriteAllBytes((Join-Path $sourceDirectory 'vetmed-root-ca.cer'), $selected.CaBytes)
    $clinicInfo = [ordered]@{version=1;hostname='vetmed.local';server_ip=$selected.ServerIp;api_port=$selected.ApiPort}
    [IO.File]::WriteAllText((Join-Path $sourceDirectory 'clinic.json'), ($clinicInfo | ConvertTo-Json -Depth 4), (New-Object System.Text.UTF8Encoding($false)))
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $packagePath = Join-Path $temporaryRoot 'VetMed-Discovered-Clinic.zip'
    [System.IO.Compression.ZipFile]::CreateFromDirectory($sourceDirectory, $packagePath)
    if (!(Test-Path -LiteralPath $packagePath -PathType Leaf)) { throw 'Could not create the temporary clinic join package.' }
    Write-Host "[DISCOVERED] Existing Vet med clinic server found at $($selected.ServerIp):$($selected.ApiPort)." -ForegroundColor Green
    Write-Host 'Verify the displayed CA code against the code shown on the existing clinic server before accepting trust.' -ForegroundColor Yellow
    & $joinScript -PackagePath $packagePath
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally { Remove-Item -LiteralPath $temporaryRoot -Recurse -Force -ErrorAction SilentlyContinue }
