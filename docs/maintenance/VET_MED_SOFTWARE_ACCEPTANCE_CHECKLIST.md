# Vet_Med V1 — Software Acceptance Checklist

**Revision date:** 2 January 2027  
**Purpose:** Verify the software as a Windows desktop/LAN application using reproducible automated checks, clean virtual machines and synthetic data.  
**Scope:** Software completion and release readiness only. A real clinic, clinic-owner approval and real patient data are not required.

## Current verified evidence (2 January 2027)

- Application integration SHA tested by run #163: `69959412cefa65f498bf03424952ec91437cd2c3` (later main commits are documentation-only).
- [Acceptance run #163](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53273409833): the previously merged `0.4.21` application stack passed 16/16 jobs.
- [Acceptance run #165](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53275795981): the `0.5.0` version-aligned candidate passed 16/16 jobs, including a fresh Windows Server 2022 NSIS build/install/launch/uninstall/first-run and installer artifact upload. This does not establish Windows 10/11 lifecycle behavior or two-computer LAN acceptance.
- PRs #18, #19 and #20 are merged. The automated run includes Python 3.12/3.14, coverage, PostgreSQL 17 migration/roles/concurrency, encrypted backup/restore, CodeQL, secret/dependency audits, Windows NSIS install/launch/uninstall and clean first-run provisioning.
- Windows first-run verified the PostgreSQL 17 service, schema migrations through `0020_entity_reconciliation`, restricted runtime DB role, local HTTPS readiness and service recovery after restart.
- **Still not evidenced on separate machines/OS installations:** two Windows PCs/VMs communicating over an isolated LAN; Windows 10 and Windows 11 native client lifecycle; full OS reboot and upgrade/repair preserving database/media; broad manual RTL/localization/accessibility review.
- The current `run-shared-clinic-lan.py` test uses two authenticated TestClient sessions inside one Python process. It is useful API/data-sharing coverage, but it is not a network test between two machines.
- A dedicated `/health/diagnostics` endpoint and desktop status screen, plus medical/invoice A4 print previews, are being added on the current release branch. Re-run CI and manually review the built screens before checking them off.
- The previous temporary `0.4.21` CI installer is unsigned and is not a published production release; a `0.5.0` installer must be built and revalidated after the version-alignment change. The canonical repository has 0 published GitHub Releases and 17 draft/test builds.

The evidence above records automated checks only. It does not waive any unchecked acceptance item below.

## 1. Source and version integrity

- [ ] Select the candidate by maturity, completeness, security, UI quality and verified tests—not commit date alone.
- [ ] Confirm all intended features from stronger source branches are present.
- [ ] Confirm no merge silently removes a working workflow, permission, migration or test.
- [ ] Record the exact canonical commit, source provenance, version and dependency lockfiles.
- [ ] Review all open PRs for duplicate or conflicting migrations before merging.

**Pass condition:** one canonical candidate contains the strongest verified implementation without regressions or unexplained source divergence.

## 2. Backend and data integrity

- [ ] Run the complete Python test suite on every supported Python version.
- [ ] Run PostgreSQL 17 migrations from a clean database and from the previous supported schema.
- [ ] Verify the runtime DB role has only required permissions; migration/admin credentials are separate.
- [ ] Test authentication, session expiry/revocation, password reset and account/IP throttling.
- [ ] Test role and module permissions on every protected route.
- [ ] Verify audit immutability/hash-chain behavior and sensitive-field visibility.
- [ ] Test upload size/type limits, malformed requests, path validation and attachment access controls.
- [ ] Test finance, inventory, stock movements, FEFO and concurrent posting/settlement.
- [ ] Test failure paths, rollback, duplicate submissions and idempotency where required.

**Pass condition:** all critical business and security invariants hold under success, failure and concurrent requests.

## 3. Database, backup and recovery

- [ ] Create encrypted PostgreSQL backup using the supported workflow.
- [ ] Verify backup integrity and manifest before restore.
- [ ] Restore into a separate disposable database/VM.
- [ ] Confirm that audit rows/events from the snapshot remain present and the audit-chain verification result is valid after restore.
- [ ] Verify records, attachment files, audit history and references after restore.
- [ ] Test truncated, corrupted, wrong-key and interrupted restore cases; verify the existing database and attachments remain unchanged for pre-mutation failures.
- [ ] Force a restore failure after attachment replacement begins; verify automatic rollback restores the pre-attempt database and file set.
- [ ] Run retention pruning with multiple verified copies and corrupt copies; confirm only old verified backups are deleted and the last verified copy is never removed.
- [ ] Confirm rollback leaves the original data usable after a failed restore.
- [ ] Verify backup retention and bounded cleanup do not delete the only valid backup.

**Pass condition:** a verified encrypted backup can restore a complete usable dataset in an isolated environment.

## 4. Windows installation and lifecycle

- [ ] Build the NSIS installer from the exact candidate commit.
- [ ] Install on clean Windows 10/11 or the declared supported Windows versions.
- [ ] Confirm first-run provisioning, TLS setup and local service/API startup.
- [ ] Confirm an existing unrelated PostgreSQL installation is detected and left untouched.
- [ ] Launch, sign in, close and relaunch the desktop application.
- [ ] Test upgrade/repair without losing user data.
- [ ] Test uninstall and confirm the documented data-retention behavior.
- [ ] Test restart and recovery after terminating the desktop process or local service.
- [ ] Test a full Windows 10 and Windows 11 OS reboot, not just an API/service restart.
- [ ] Test upgrade and Repair from a prior installer version on both supported Windows client versions while preserving database, uploads, certificates and settings.
- [ ] Verify installer and release artifacts, checksums, manifest and signing status.

**Pass condition:** clean install, first run, normal operation, restart, upgrade/repair and uninstall behave predictably without data loss.

## 5. LAN and multi-client behavior

Use two disposable Windows VMs or test machines on an isolated private network; no clinic environment is needed.

- [ ] Configure one test server and one test client.
- [ ] Join the client through the documented onboarding flow.
- [ ] Verify HTTPS trust and reject invalid/untrusted certificates from the separate client machine.
- [ ] Run UDP discovery from the client adapter and complete the interactive join flow; confirm the fingerprint code and that only the public CA certificate is transferred.
- [ ] Verify separate test accounts and role boundaries from both clients.
- [ ] Create/update synthetic records from both clients.
- [ ] Run simultaneous inventory and financial updates.
- [ ] Disconnect/reconnect the client and restart the server.
- [ ] Restart the server OS while the client is connected; verify client reconnection, API/database readiness and no duplicate/lost/partially committed records.
- [ ] Confirm no duplicate, lost or partially committed transactions.

**Pass condition:** two clients can use the same test environment safely through interruption and recovery.

## 6. Desktop UI and usability

- [ ] Review every primary screen and critical workflow for consistency and completeness.
- [ ] Verify Arabic RTL layout, text direction, number/date formatting and Arabic validation messages.
- [ ] Verify English LTR behavior where localization is implemented.
- [ ] Test keyboard navigation, focus visibility, labels, contrast and reduced-motion behavior.
- [ ] Test loading, empty, success, validation, permission-denied and network-error states.
- [ ] Review the server status page for API, database/schema, file-store and backup-target states, including degraded/unavailable conditions.
- [ ] Verify dedicated medical-report and invoice print previews, A4 page layout, Arabic RTL shaping, and isolation of Latin identifiers/phone numbers.
- [ ] Check layout at the minimum supported window size and common display scaling levels (100%, 125%, 150%, 200%) and common resolutions.
- [ ] Test keyboard-only operation, visible focus, accessible names/roles, contrast and Windows Narrator or NVDA on all primary screens.
- [ ] Verify dangerous/destructive actions require clear confirmation and provide recoverable feedback.
- [ ] Check for clipped text, overlapping controls, inconsistent spacing and unusable tables/forms.

**Pass condition:** no critical screen or workflow is visually broken, inaccessible or misleading.

## 7. Security and release review

- [ ] Run dependency audits for Python, Node and native components.
- [ ] Run static analysis/SAST and secret scanning on the release candidate.
- [ ] Review TLS, certificate storage, Windows ACLs, secrets, logs and local data directories.
- [ ] Check request limits, throttling, session controls and abuse-resistant error behavior.
- [ ] Run concurrency/load tests and record limits/results.
- [ ] Confirm no test fixtures, screenshots, logs or artifacts contain real personal data.
- [ ] Publish a changelog, known-limitations list, version and reproducible build evidence.
- [ ] Record the exact test results and any remaining accepted limitations.

**Pass condition:** no unresolved critical/high defect affecting confidentiality, integrity, authentication, backup recovery or core workflows.

## 8. Final completion decision

A software release may be marked **complete** when Sections 1–7 pass or any remaining non-critical limitation is explicitly documented and accepted. Clinic pilots, clinic sign-off, printers/peripherals and live clinical operations are outside this software completion decision.

| Area | Result | Evidence / commit |
|---|---|---|
| Source/version integrity |  |  |
| Backend and database |  |  |
| Backup and restore |  |  |
| Windows installer/lifecycle |  |  |
| LAN/multi-client |  |  |
| UI/localization/accessibility |  |  |
| Security/release review |  |  |
