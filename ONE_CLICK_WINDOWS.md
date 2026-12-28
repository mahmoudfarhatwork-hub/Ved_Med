# Vet med 0.4.21 — Windows build and clinic trial deployment

> **Current status — 28 December 2026:** This runbook contains inherited deployment steps and must be matched to the exact source branch being built. The canonical repository `mahmoudfarhatwork-hub/Ved_Med` currently has no published GitHub Release; its 17 releases are draft/test builds. `0.4.21` is a source candidate, not a production installer. PR #18 and #19 have each passed 16/16 exact-head CI jobs; PR #20's duplicate-candidate pagination fix is under exact-head validation in [run #52360940492](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52360940492). See [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) before using any installer or server instructions.

## Current source and release status

- Canonical source: `mahmoudfarhatwork-hub/Ved_Med`.
- Source candidate: `0.4.21`; **not released**.
- Published GitHub Releases in the canonical repository: **0**. It currently contains 17 draft/test-build releases.
- Historical `v0.4.20` was published in the source repository `veterinarydev-png/Ved_Med`; its tag and installer have not been migrated to the canonical repository.
- Windows artifacts attached to PR runs are test builds only. They are temporary, exact-commit artifacts, not production releases or signed installers.
- The latest tested source branch uses the Tauri 2.12.x toolchain and a committed npm lockfile. Build from the exact branch/commit being tested; do not assume an old local checkout is current.

## Important: what the EXE contains

The NSIS EXE is the **Windows desktop client only**. It does not install PostgreSQL, the FastAPI clinic API, the clinic TLS certificate, or the firewall rule. A multi-PC clinic deployment needs:

- One Windows server PC running PostgreSQL 17 and the Vet med API.
- One or more Windows client PCs running the Vet med desktop EXE.
- A private clinic LAN with HTTPS trust configured.

All desktop clients connect to one API. Only the server connects to PostgreSQL. Never share a live SQLite file across PCs.

## Download and verify the candidate

There is currently **no published production installer** in the canonical repository. Do not follow older instructions to download a `v0.4.20` asset from the canonical Releases page.

For isolated QA only, use the Windows installer artifact attached to a successful GitHub Actions run for the exact branch and commit under test. Verify the artifact name, run SHA, manifest and installer SHA-256 before using it. Do not deploy a PR artifact to a live clinic or treat its SHA-256 as proof of publisher identity. A production installer requires the final accepted main SHA, a published release manifest and Authenticode signing.

## Build from source (Windows 10/11 x64)

On an Internet-connected Windows x64 build PC:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\BUILD_VET_MED_ONE_CLICK.ps1 -ApiBaseUrl https://vetmed.local:8765
```

Or double-click `START_VET_MED_BUILD.cmd`.

The bootstrap/build process checks or prepares the Windows build tools, Node.js 22/npm 10, Rust MSVC and the Tauri NSIS package. It runs the frontend typecheck/build and produces the installer plus a SHA-256 manifest under:

```text
apps\desktop\src-tauri\target\release\bundle\nsis\
```

The desktop npm lockfile is already committed. Do not regenerate it as a prerequisite for this release.

Use the exact API origin that the clinic server certificate covers. The CI release build defaults to `https://vetmed.local:8765`. If the clinic uses another DNS name or IP, the certificate SAN and the client build's `ApiBaseUrl` must match.

## Prepare the clinic server

The following is a server deployment, separate from installing the desktop EXE.

1. Prepare a dedicated Windows server PC and reserve a stable LAN IP.
2. Install Docker Desktop/Engine with Compose, or provide a separately managed PostgreSQL 17 service. The repository's supplied Compose file binds PostgreSQL to `127.0.0.1:5432` only.
3. Copy `.env.example` to `apps/server/.env`. Set a long random PostgreSQL password and use the same value in `VETMED_DATABASE_URL`. Never commit or send this secret file.
4. Configure `VETMED_DATA_DIR` for protected application data. Set `VETMED_BACKUP_DIR` to a dedicated separate drive or approved network backup target; do not use the Windows system drive.
5. From the repository root, start PostgreSQL:

```powershell
docker compose --env-file apps/server/.env up -d postgres
```

6. Run `scripts/start-server.ps1`. It installs the API runtime requirements, runs Alembic migrations, and starts the API. Production mode refuses SQLite.
7. **Match onboarding to the branch being tested.** The current main baseline uses loopback-only first-administrator bootstrap with a one-time token stored under `apps/server/data/bootstrap.token`. PR #18 replaces this with a first-administrator flow restricted to the server computer and removes the bootstrap token. Do not mix the two procedures; use the one implemented by the exact build you installed.
8. Create the clinic certificate on the server, replacing the sample IP:

```powershell
.\scripts\create-lan-certificate.ps1 -DnsName vetmed.local -ServerIp 192.168.1.10
```

9. Configure DNS or the Windows hosts file so `vetmed.local` resolves to the reserved server IP. Run `scripts/install-api-task.ps1` from an elevated PowerShell window to register the API startup task. Confirm the task and API health endpoint.
10. Copy **only** `apps/server/certs/vetmed-root-ca.crt.pem` to each client PC. Never copy either private key. Trust the CA on each client, configure DNS/hosts, and run `scripts/allow-lan-api.ps1` as Administrator on the server to permit TCP/8765 from the local subnet on the Private profile.

Keep PostgreSQL port 5432 loopback-only. Do not port-forward 5432 or 8765 to the Internet.

## Install client PCs

1. For isolated QA only, install the Windows artifact built from the exact candidate commit. No production installer is currently published.
2. Trust the clinic CA certificate on that PC.
3. Confirm `vetmed.local` resolves to the server.
4. Open the app and sign in using an administrator-created account.
5. Open `https://vetmed.local:8765/health/ready` from each client browser and confirm it reports ready before testing the desktop app.

## Clinic trial acceptance

For software acceptance, use two disposable Windows VMs or test PCs on an isolated private LAN with synthetic owners, animals and financial records. No real clinic, clinic-owner approval or real patient data is required to complete software QA. A separate real-clinic pilot is an optional operational rollout check; do not enter real patient or owner information before the clinic authorizes live deployment.

- [ ] Clean installation and first launch on every client PC.
- [ ] Server starts after reboot; API Task Scheduler task recovers after a controlled restart.
- [ ] Every client reaches the same clinic data through HTTPS.
- [ ] Create owner, animal, visit, diagnosis, prescription, vaccination, attachment and follow-up; verify the complete patient file.
- [ ] Create invoices, partial payments, refunds and expenses; verify EGP totals and cashbook.
- [ ] Receive stock, dispense FEFO, adjust stock, perform stocktake, return stock and settle a supplier credit note.
- [ ] Test separate staff accounts: a clinical/inventory user without `finance.view` must not see financial values or cashbook records.
- [ ] Test two clients making concurrent updates and verify no duplicate payment, over-collection or stock oversell.
- [ ] Print clinical and financial reports; verify layout, clinic identity and confidentiality.
- [ ] Create an encrypted backup on separate media, verify it, then restore it to an isolated staging environment and inspect records and attachments.
- [ ] Record defects, screenshots, Windows version, number of client PCs and exact reproduction steps.

## Release and safety boundary

GitHub Actions success proves the automated checks passed on the tested commit. It does not certify the clinic network, Windows service account, firewall, printers, physical backup media or real clinic workflows. Keep software QA on synthetic data. The mandatory software acceptance gate is the two-client isolated-LAN test in [VET_MED_SOFTWARE_ACCEPTANCE_CHECKLIST.md](docs/maintenance/VET_MED_SOFTWARE_ACCEPTANCE_CHECKLIST.md); real-clinic sign-off and live clinical operations are separate operational rollout checks.

Restore is destructive and must be rehearsed on staging first. Keep the backup passphrase separate from the backup drive.