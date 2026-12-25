# Vet med — Security Notes

## Trust boundaries

- Windows client PCs call the local FastAPI service over HTTPS on the clinic LAN.
- Only the server process connects to PostgreSQL. Port 5432 must remain loopback-only.
- Internet access is not needed for ordinary clinic operation. Do not publish ports 5432 or 8765 on the public router.
- First-admin setup status and creation are loopback-only. The API allows exactly one initial administrator while the users table is empty and serializes concurrent PostgreSQL requests with a transaction advisory lock. There is no shared or embedded activation code.

## Identity and sessions

- Passwords are hashed with Argon2id through `argon2-cffi`.
- Bearer tokens are random, are stored hashed in the database and expire. Logout, account disable and admin password reset revoke sessions.
- Failed login attempts are rate-limited by username+IP and by IP.
- The desktop client keeps the active bearer token in `sessionStorage`, not persistent `localStorage`. A full native credential-manager integration is still a release enhancement.

## Authorization

- Permissions are individual `module.action` records, evaluated by the API on every protected route.
- Granting `edit` or `delete` for a clinical module does not grant access to finance or another module.
- Child clinical records verify the parent pet/visit scope as well as the action permission.
- Medical report sections are independently omitted unless the matching `*.view` permission exists. In particular, `medical_history.view` protects the history JSON.
- Financial endpoints do not rely on front-end hiding. The API requires `finance.view`, `finance.create`, or `finance.manage` as appropriate. Clinic identity updates require `clinic.manage`. Financial currency is fixed to EGP across settings, API and database constraints; non-EGP profile updates are rejected. Migration `0007_egyptian_pound_only` stops if any historical invoice snapshot is not EGP and never silently relabels its amount. Each invoice still snapshots clinic identity so later edits do not alter the saved receipt identity.

## Audit

- The API records action, actor, entity, field, old/new values, timestamp, device label and client IP where available.
- Events are hash-chained. PostgreSQL and SQLite test schemas reject ordinary UPDATE/DELETE operations against `audit_events`.
- This is tamper-evident, not mathematically immutable. A person with full database/server/Windows administrator access can alter the database and potentially rebuild the chain. Use encrypted off-device backups and a separate signed checkpoint system for stronger evidence.
- A client-provided `X-Device-ID` is an audit label, not cryptographic device attestation. Do not treat it as proof of hardware identity.

## Network / TLS

- Create a clinic-specific root CA and server certificate on the server PC.
- Protect the entire `apps/server/certs` directory with Windows ACLs. Do not distribute `vetmed-root-ca.key.pem` or `vetmed-server.key.pem`.
- Copy only `vetmed-root-ca.crt.pem` to client PCs and add it to the trusted root store for the appropriate Windows users.
- The firewall helper restricts port 8765 to the LocalSubnet on the Private profile. Verify the rule on the actual clinic network.

## Backup and recovery

- `.vmbak` backups use Scrypt-derived AES-256-GCM encryption and a SHA-256 manifest.
- Use a long passphrase (16+ characters) that is stored separately from the USB drive.
- A successful checksum is not a restore test. Periodically restore to an isolated staging database and validate owners, pets, medical records, attachments and audit-chain verification.
- Stop the API before a destructive restore. The Windows restore helper fails closed if TCP/8765 still has a listener or the `VetMed API` scheduled task is running. Never test restore on the only production database.
- The USB backup helper defaults to a ready removable drive other than the Windows system drive, and performs an integrity verification after creating a new `.vmbak`. Some external USB SSD/HDD devices report as fixed drives; use the explicit override only after physically verifying the destination.

## Before live patient data

1. Run the application on the real Windows server and client PCs.
2. Verify PostgreSQL migrations and concurrent writes using two or more clinic devices.
3. Verify HTTPS certificate trust and the firewall from each client PC.
4. Test role/permission denials for every enabled module, including finance isolation.
5. Run and restore an encrypted backup from the USB drive.
6. Check printed medical reports and financial reports for confidentiality and accuracy.
7. Confirm clinic-specific retention, consent, access and data-protection obligations with the clinic owner.


## Financial data integrity — EGP-only

`EGP` is a system invariant, not a tenant preference. The display symbol is `ج.م.`. Do not change legacy invoice currency labels directly in SQL. If the migration detects a foreign-currency invoice, take a verified backup and reconcile it through a documented historical exchange-rate process before migrating; preserve the original amount, original currency and converted amount as an auditable record.


## Supplier returns and credit settlement

- Supplier-return source fields and line snapshots are protected by database triggers against ordinary UPDATE/DELETE. Only a constrained settlement status transition is allowed on the header; the batch stock adjustment and audit event remain separate immutable records.
- Supplier-credit settlement rows are append-only. The API locks the supplier-return row while computing the outstanding credit, rejects amounts above the remaining balance, and inserts the settlement and cashbook income row in one transaction.
- Do not record a supplier credit note as cash until money or a bank/card/wallet receipt is actually received. Partial receipts create separate cashbook entries; the accumulated settlement amount cannot exceed the credit-note total.
- Supplier-return audit events require `inventory.view`; actual cashbook settlement events and settlement history require `finance.view`. Recording collections requires `finance.create`.


## Hardening and automated acceptance verified on 25 December 2026

- Login-attempt records are retained for 30 days. Old rows are removed in batches of at most 500 during login processing; an IP-address index supports throttling queries. This retention applies to `login_attempts`, not the clinical audit history.
- Upload request bodies are capped before multipart spooling: 26 MiB for pet attachment requests and 6 MiB for profile-photo requests. The ASGI middleware checks declared Content-Length and counts streamed/chunked bytes. Route-level file limits remain separate.
- Dependency pins require `cryptography>=50.0.0,<51`, `Pillow>=13,<14`, and the patched Vite release. The npm and Python dependency audits passed.
- V1 acceptance run #51787724653 (run #97) completed successfully: all 15 acceptance jobs and the final V1 release gate passed.
- CodeQL security-extended analysis ran for Python and JavaScript/TypeScript. Gitleaks scanned the PR changes and all fetched Git refs/history (549 commits, approximately 6.59 MB); no secrets were detected. Three exact deterministic fixture/prose matches are allowlisted in `.gitleaks.toml`.
- RustSec `cargo audit` passed after updating `serde_json` to 1.0.157, the Serde family to 1.0.230, `pin-project-lite` to 0.2.19, and `sha2` 0.11 to 0.11.3. Three non-blocking transitive warnings remain: `chrono` is unmaintained, `proc-macro-error` is unmaintained, and `glib` has an unsoundness advisory. They are not reported as fixed.
- Python backend branch coverage was 78.10% across 283 passing tests; CI now requires at least 75%. The workflow also runs a 30-second API readiness soak. This is a short regression soak, not a multi-hour load or endurance test.
- PostgreSQL 17 migration, least-privilege runtime role, inventory/finance concurrency, and encrypted backup/restore jobs passed. Backend suites passed on Python 3.12 and 3.14.
- Windows Server 2022 first-run acceptance passed on a clean hosted runner: installer build, install, launch, uninstall, fresh PostgreSQL 17 setup, database migrations, TLS trust, LocalService ACLs, runtime-role isolation, API readiness, and service-restart recovery. A standard non-admin Windows user also completed trusted HTTPS checks to localhost and the server LAN address. The pre-existing image PostgreSQL 14 service remained untouched.
- Candidate installer: `Vet med_0.4.21_x64-setup.exe`. SHA-256: `E46A27B153E0077926411F207DE65AC583369DE45C175F053ED0384A15E70C6E`. It is not Authenticode-signed; a matching hash verifies integrity, not publisher identity.
- Physical two-PC LAN migration/cutover, full power-loss/reboot recovery, external USB-media restore, printer/peripheral checks, and clinic-owner/field acceptance remain unverified and require physical testing.


## Scope of automated review

The V1 acceptance workflow now includes CodeQL/SAST, PR and full-history secret scanning, RustSec `cargo audit`, npm and Python dependency audits, a Python branch-coverage floor, a 30-second readiness soak, PostgreSQL 17 migration/concurrency/backup-restore tests, and Windows installer/first-run acceptance. These checks do not replace physical clinic LAN and external-media acceptance or a longer-duration load/soak test.
