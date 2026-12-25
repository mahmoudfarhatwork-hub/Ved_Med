# Vet med server migration and host handoff

This workflow moves a live clinic from its current Windows host to a newly installed Windows host. It transfers the PostgreSQL database and patient attachments, verifies the encrypted archive, restores only while the target API is offline, migrates the restored schema forward, and then converts the former host into a normal clinic client.

It deliberately does **not** copy PostgreSQL data files while the database is running. It uses Vet med's encrypted VMBK archive and the existing coordinated restore path.

## Safety rules

- Both hosts must run the same clinic release or a target release that supports forward Alembic migrations from the source version.
- Keep both PCs on the same trusted Private LAN.
- Do not run source snapshot preparation until you are ready to freeze clinic writes.
- The source API task is stopped and disabled after the final snapshot. This prevents the old host from restarting as a second primary after a reboot.
- The target must be freshly installed, healthy, and still have first-administrator setup available. The receiver refuses a target with any user accounts.
- The archive is encrypted. The receiver token and backup passphrase are separate secrets. The sender checks the target CA fingerprint and uses TLS with the discovered CA as its trust anchor.
- A successful upload only means the encrypted archive is verified and staged. It does not mean the database has been restored.
- Do not enable the old API once the new host has accepted live clinic changes. That would create two divergent clinic databases.

## Data-preserving migration

### 1. Install an empty standby host while the old clinic remains online

On the **new/target PC**, copy the installer from a trusted source and open PowerShell as Administrator. Set the installer hook bypass for that installer process only so it does not auto-join the currently running source clinic:

```powershell
$installer = "C:\Users\Public\Downloads\Vet-med_0.4.21_x64-setup.exe"
$previous = $env:VETMED_SKIP_SERVER_SETUP
$env:VETMED_SKIP_SERVER_SETUP = "1"
try {
    $process = Start-Process -FilePath $installer -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "Vet med installer failed or was cancelled." }
}
finally {
    if ($null -eq $previous) {
        Remove-Item Env:\VETMED_SKIP_SERVER_SETUP -ErrorAction SilentlyContinue
    } else {
        $env:VETMED_SKIP_SERVER_SETUP = $previous
    }
}
```

Then run the bundled standby-target script:

```powershell
& "C:\Program Files\Vet med\resources\server-package\scripts\install-server-migration-target.ps1"
```

It runs the ordinary first-run provisioning, prepares the receiver, and prints the target's one-time 384-bit receiver token and TLS CA verification code. The target remains an empty standby host. **Do not create its first administrator, enter clinic records, or let employees use it.**

Return to the **old/source PC** and open Vet med → Server Migration. Discover the standby target on UDP/8766, select its IP, and compare the displayed CA verification code with the code shown on the new PC. The discovery result is only a candidate; the sender repeats the nonce and certificate checks before transferring data.

Do not reinstall or re-join any other clinic workstation while two independent Vet med servers are visible on the LAN.

### 2. Freeze the source and create its final snapshot

Only after the standby host is ready and its certificate has been checked, open PowerShell as Administrator on the **old/source PC** and run:

```powershell
& "$env:ProgramData\VetMed\scripts\prepare-server-migration-source.ps1"
```

The script checks source readiness, stops the Vet med API, waits until TCP/8765 has no listener, and creates a final encrypted PostgreSQL + uploads archive. It then disables the old `VetMed API` scheduled task.

It prints the archive path and SHA-256 digest. Keep the old PC offline as a clinic host from this point onward.

If the final snapshot fails before the old task is disabled, the script attempts to restart the source API. If you deliberately abort **before the target starts accepting clinic changes**, you may restore the old host:

```powershell
Enable-ScheduledTask -TaskName "VetMed API"
Start-ScheduledTask -TaskName "VetMed API"
```

If the old API is restarted, discard the previous archive and take a new final snapshot later.

### 3. Send the final archive over the LAN

On the old PC, enter the exact archive path printed by the snapshot script in the migration page and copy the generated command, or run:

```powershell
& "$env:ProgramData\VetMed\scripts\send-server-migration.ps1" -BackupFile "C:\ProgramData\VetMed\data\server-migration-outbox\VetMed_YYYYMMDD_HHMMSS_ffffff.vmbak" -TargetIPv4 "192.168.1.50"
```

Enter the CA verification code shown on the target PC, then its one-time token, then the encrypted backup passphrase. The sender checks the target's nonce-bound UDP discovery response, compares the CA SHA-256 pin, validates HTTPS, and streams the archive without loading it all into memory.

The receiver checks the supplied digest, decrypts and verifies the VMBK manifest, checks the PostgreSQL payload type/path, and publishes one pending archive. A wrong token or failed verification does not consume the token. A successful staging consumes it. If power loss or a process crash leaves a `.processing` token without a pending archive, inspect the target and then run `recover-server-migration-receiver.ps1` as Administrator. It stops the receiver before restoring the token and refuses recovery if a verified pending archive exists.

### 4. Restore on the target while its API is offline

On the new PC, open PowerShell as Administrator:

```powershell
& "$env:ProgramData\VetMed\scripts\complete-server-migration.ps1"
```

The script:
1. Rechecks that first-admin setup is still available.
2. Disables and stops the target API and waits for TCP/8765 to close.
3. Invokes the existing destructive restore path, which validates the archive again and uses a pre-restore recovery snapshot.
4. Applies forward Alembic migrations using the protected database migration credential.
5. Starts the target API and waits for database/storage readiness.
6. Confirms the restored database contains the clinic administrator.
7. Moves the encrypted archive into the completed recovery folder.

The API is not re-enabled until restore and schema migration succeed. On a failure, keep the target API disabled and retain the encrypted archive and the old source host.

### 5. Convert the former host into a client

Copy the new target's join ZIP to the old PC using a trusted USB drive. The target setup creates it under:

`C:\Users\Public\Documents\Vet med\VetMed-Clinic-Join.zip`

On the old PC, run:

```powershell
& "$env:ProgramData\VetMed\scripts\demote-old-server-to-client.ps1" -PackagePath "C:\Users\[user]\Desktop\VetMed-Clinic-Join.zip"
```

The script keeps the old API task disabled, imports the new clinic CA only after the join-code confirmation, changes the clinic hostname mapping, and checks the new API readiness. The old PostgreSQL service and old data are intentionally retained for rollback; they are not used as the active clinic server.

### 6. Reconnect every remaining client PC

On each existing workstation other than the new server and the former source PC, open PowerShell as Administrator and run:

```powershell
& "$env:ProgramData\\VetMed\\scripts\\discover-and-join-clinic.ps1"
```

This reruns nonce-bound LAN discovery and the verified join flow, then updates that workstation's `vetmed.local` mapping to the new server address. Compare the CA verification code with the code shown on the new target before accepting trust. If discovery is unavailable, use the new target's join ZIP with `join-clinic.ps1`.

Do not assume an already-installed client changes its saved server address automatically. Check readiness from every workstation before allowing clinic work to resume.

## Fresh clinic mode (no data)

To create a completely new empty clinic instead:
1. Stop and disable the old API using the source freeze script only if the old host must be retired.
2. Install the new target while the old host is offline.
3. Do **not** prepare a migration receiver, send an archive, or run the completion/restore script.
4. Create the first administrator on the new host.
5. Use the new target's join ZIP with `demote-old-server-to-client.ps1` on the former host.
6. On every other existing workstation, rerun discovery from elevated PowerShell:

```powershell
& "$env:ProgramData\\VetMed\\scripts\\discover-and-join-clinic.ps1"
```

Compare the CA verification code with the new server before accepting the join. Existing clients may still map `vetmed.local` to the former host's IP, so each workstation must be checked individually before resuming clinic work.

No patient, finance, inventory, staff, audit, or attachment data is copied in fresh mode. Keep the old encrypted backup if the clinic may need historical records later.

## What is transferred and what is regenerated

The archive contains the source PostgreSQL database and the uploads/attachment store. The target keeps its own newly generated TLS server certificate and CA; it does not inherit the old host's private TLS keys. This is why the former host and other clients must trust the new target's join package.

The workflow retains the source's old database and the encrypted archive. It does not automatically remove the old PostgreSQL installation or old data directory.

## Validation status and limitations

Automated unit/API/contract tests are included for archive staging, SHA-256 mismatch, wrong passphrases, one-time receiver token claims, HTTPS-only access, and refusal to overwrite an initialized target. The scripts are bundled with the server payload.

A physical two-PC LAN transfer/restore/cutover has not yet been performed. The desktop app now includes a primary-administrator migration workspace with LAN discovery, target selection, data-transfer/fresh-clinic modes, copyable PowerShell commands and live status from the current server. Administrative scripts still run locally in an elevated PowerShell window on each PC; the app does not remotely elevate commands or claim unverified progress. Do not treat CI success as proof of a physical clinic migration.
