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

### 1. Freeze the source and create its final snapshot

On the **old/source PC**, open PowerShell as Administrator and run:

```powershell
& "C:\ProgramData\VetMed\scripts\prepare-server-migration-source.ps1"
```

The script checks source readiness, stops the Vet med API, waits until TCP/8765 has no listener, and creates a final encrypted PostgreSQL + uploads archive. It then disables the old `VetMed API` scheduled task.

It prints the archive path and SHA-256 digest. Keep the old PC offline as a clinic host from this point onward.

To abort **before** the new server is activated, run:

```powershell
Enable-ScheduledTask -TaskName "VetMed API"
Start-ScheduledTask -TaskName "VetMed API"
```

If you do that, discard the old archive and take a new final snapshot later.

### 2. Install the new target host

Install Vet med normally on the **new/target PC** while the old API remains stopped. This matters because the installer automatically discovers an existing LAN server; with the source offline, the new PC can be installed as a fresh host.

Do not create the first administrator yet. Keep the new clinic database empty.

### 3. Prepare the target receiver

On the new PC, open PowerShell as Administrator:

```powershell
& "C:\ProgramData\VetMed\scripts\prepare-server-migration-target.ps1"
```

The script checks API/database/storage readiness and confirms first-admin setup is still available. It creates one 384-bit random receiver token protected by Windows ACLs and prints it once along with the target TLS CA verification code.

Keep both values private. The receiver token can be used once.

### 4. Send the final archive over the LAN

On the old PC, transfer the encrypted `.vmbak` file by LAN to the prepared target. Run:

```powershell
& "C:\ProgramData\VetMed\scripts\send-server-migration.ps1" -BackupFile "D:\VetMedMigration\VetMed_YYYYMMDD_HHMMSS_ffffff.vmbak" -TargetIPv4 "192.168.1.50"
```

Enter the CA verification code shown on the target PC, then the one-time token, then the archive passphrase. The sender checks the target's nonce-bound UDP discovery response, compares the CA SHA-256 pin, validates HTTPS, and streams the archive without loading it all into memory.

The receiver checks the supplied digest, decrypts and verifies the VMBK manifest, checks the PostgreSQL payload type/path, and publishes one pending archive. A wrong token or failed verification does not consume the token. A successful staging consumes it. If power loss or a process crash leaves a `.processing` token without a pending archive, inspect the target and then run `recover-server-migration-receiver.ps1` as Administrator. It stops the receiver before restoring the token and refuses recovery if a verified pending archive exists.

### 5. Restore on the target while its API is offline

On the new PC, open PowerShell as Administrator:

```powershell
& "C:\ProgramData\VetMed\scripts\complete-server-migration.ps1"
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

### 6. Convert the former host into a client

Copy the new target's join ZIP to the old PC using a trusted USB drive. The normal target installer creates it under:

`C:\Users\Public\Documents\Vet med\VetMed-Clinic-Join.zip`

On the old PC, run:

```powershell
& "C:\ProgramData\VetMed\scripts\demote-old-server-to-client.ps1" -PackagePath "C:\Users\[user]\Desktop\VetMed-Clinic-Join.zip"
```

The script keeps the old API task disabled, imports the new clinic CA only after the join-code confirmation, changes the clinic hostname mapping, and checks the new API readiness. The old PostgreSQL service and old data are intentionally retained for rollback; they are not used as the active clinic server.

Other clinic PCs can continue using automatic discovery or their normal join ZIP. Verify each device reaches the new host before allowing clinic work to resume.

## Fresh clinic mode (no data)

To create a completely new empty clinic instead:
1. Stop and disable the old API using the source freeze script only if the old host must be retired.
2. Install the new target while the old host is offline.
3. Do **not** prepare a migration receiver, send an archive, or run the completion/restore script.
4. Create the first administrator on the new host.
5. Use the new target's join ZIP with `demote-old-server-to-client.ps1` on the former host.

No patient, finance, inventory, staff, audit, or attachment data is copied in fresh mode. Keep the old encrypted backup if the clinic may need historical records later.

## What is transferred and what is regenerated

The archive contains the source PostgreSQL database and the uploads/attachment store. The target keeps its own newly generated TLS server certificate and CA; it does not inherit the old host's private TLS keys. This is why the former host and other clients must trust the new target's join package.

The workflow retains the source's old database and the encrypted archive. It does not automatically remove the old PostgreSQL installation or old data directory.

## Validation status and limitations

Automated unit/API/contract tests are included for archive staging, SHA-256 mismatch, wrong passphrases, one-time receiver token claims, HTTPS-only access, and refusal to overwrite an initialized target. The scripts are bundled with the server payload.

A physical two-PC LAN transfer/restore/cutover has not yet been performed. The desktop app now includes a primary-administrator migration workspace with LAN discovery, target selection, data-transfer/fresh-clinic modes, copyable PowerShell commands and live status from the current server. Administrative scripts still run locally in an elevated PowerShell window on each PC; the app does not remotely elevate commands or claim unverified progress. Do not treat CI success as proof of a physical clinic migration.
