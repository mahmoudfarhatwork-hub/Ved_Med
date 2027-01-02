# Vet_Med V1 — Software Acceptance Checklist

**Revision date:** 2 January 2027  
**Purpose:** Verify the software as a Windows desktop/LAN application using reproducible automated checks, clean virtual machines and synthetic data.  
**Scope:** Software completion and release readiness only. A real clinic, clinic-owner approval and real patient data are not required.

## Current verified evidence (2 January 2027)

- Application integration SHA tested by run #163: `69959412cefa65f498bf03424952ec91437cd2c3` (later main commits are documentation-only).
- [Acceptance run #163](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53273409833): all 15 validation jobs and the final V1 automated acceptance gate passed.
- PRs #18, #19 and #20 are merged. The automated run includes Python 3.12/3.14, coverage, PostgreSQL 17 migration/roles/concurrency, encrypted backup/restore, CodeQL, secret/dependency audits, Windows NSIS install/launch/uninstall and clean first-run provisioning.
- Windows first-run verified the PostgreSQL 17 service, schema migrations through `0020_entity_reconciliation`, restricted runtime DB role, local HTTPS readiness and service recovery after restart.
- **Not yet evidenced:** two separate Windows VMs/test PCs communicating over an isolated LAN; full disposable-VM backup failure/rollback scenarios; a full OS reboot and upgrade/repair; broad manual RTL/localization/accessibility review.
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
- [ ] Verify records, attachment files, audit history and references after restore.
- [ ] Test truncated, corrupted, wrong-key and interrupted restore cases.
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
- [ ] Verify installer and release artifacts, checksums, manifest and signing status.

**Pass condition:** clean install, first run, normal operation, restart, upgrade/repair and uninstall behave predictably without data loss.

## 5. LAN and multi-client behavior

Use two disposable Windows VMs or test machines on an isolated private network; no clinic environment is needed.

- [ ] Configure one test server and one test client.
- [ ] Join the client through the documented onboarding flow.
- [ ] Verify HTTPS trust and reject invalid/untrusted certificates.
- [ ] Verify separate test accounts and role boundaries from both clients.
- [ ] Create/update synthetic records from both clients.
- [ ] Run simultaneous inventory and financial updates.
- [ ] Disconnect/reconnect the client and restart the server.
- [ ] Confirm no duplicate, lost or partially committed transactions.

**Pass condition:** two clients can use the same test environment safely through interruption and recovery.

## 6. Desktop UI and usability

- [ ] Review every primary screen and critical workflow for consistency and completeness.
- [ ] Verify Arabic RTL layout, text direction, number/date formatting and Arabic validation messages.
- [ ] Verify English LTR behavior where localization is implemented.
- [ ] Test keyboard navigation, focus visibility, labels, contrast and reduced-motion behavior.
- [ ] Test loading, empty, success, validation, permission-denied and network-error states.
- [ ] Check layout at the minimum supported window size and common display scaling levels.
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
