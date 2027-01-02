# Vet_Med — Current Project Status

**Snapshot:** 2 January 2027  
**Canonical repository:** [mahmoudfarhatwork-hub/Ved_Med](https://github.com/mahmoudfarhatwork-hub/Ved_Med)  
**Application integration SHA validated by run #163:** `69959412cefa65f498bf03424952ec91437cd2c3`  
**Source version:** `0.5.0` proposed release; version alignment is pending CI validation on this branch.

> This file is the current status source of truth. Historical PR snapshots and earlier status documents must not override this record.

## Integration status

**All three V1 feature PRs are merged into `main` in dependency order. No force-push was used.**

| PR | Feature | Merge commit | Result |
|---|---|---|---|
| [#20 — owner/pet duplicate reconciliation](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/20) | Reversible owner/pet reconciliation, pagination and audit history | `a014553d3d1741c28f39db53b44dfe3b26fbfa2c` | Merged into #19 |
| [#19 — invoice stock returns and safe voids](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/19) | Append-only physical returns, guarded voids and stock accounting | `bb28924b9efe2f9bf950083b53c80983b34f5b6d` | Merged into #18 |
| [#18 — clinic onboarding, LAN discovery and server migration](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/18) | First-admin/staff setup, private-LAN discovery and guarded server migration | `69959412cefa65f498bf03424952ec91437cd2c3` | Merged into `main` |

All three PRs are closed and merged. The current main branch contains the complete integrated feature stack. Later commits refreshed documentation only; no application source code changed after the tested application SHA.

## Automated acceptance on main

<badge color="success">Passed — 16/16 jobs</badge>

[Workflow run #163 — exact main commit](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53273409833)

- Branch: `main`
- Exact tested SHA: `69959412cefa65f498bf03424952ec91437cd2c3`
- Workflow conclusion: `success`; 15 validation jobs plus the V1 automated acceptance gate all passed.
- Python 3.12 and 3.14 backend regression/migration suites and branch coverage passed.
- PostgreSQL 17 migrations, runtime-role isolation, inventory/finance concurrency and encrypted backup/restore passed.
- Frontend typecheck/build, npm dependency audit, Python and Rust dependency audits, CodeQL and full-history secret scanning passed.
- Windows NSIS build, install, launch, uninstall, clean first-run provisioning and service recovery passed.
- The Windows first-run test verified PostgreSQL 17 installation, migrations through `0020_entity_reconciliation`, the DML-only `vetmed_app` runtime role, local HTTPS API readiness and service recovery after restart.

The earlier exact-head validation of the combined PR stack also passed in [run #162](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53271964335). Run #163 is the final automated check against the merged `main` SHA.

## Release and installer state

- The canonical repository currently has **0 published GitHub Releases** and **17 draft/test-build releases**. A green CI run does not publish a production release.
- The proposed `0.5.0` version bump is awaiting CI on the release branch. The last built installer remains the previous `0.4.21` artifact; the historical `v0.4.20` release belongs to the source repository and has not been migrated here.
- Run #163 produced the temporary Actions artifact `vet-med-v1-installer-163`, containing `Vet med_0.4.21_x64-setup.exe` and `Vet-med-release-manifest.txt`. The artifact expires **9 January 2027**.
- Installer SHA-256 from its manifest: `FAF3FF05E01DDE29C83D395B635E0AD09595A544F8FE6198A33AF47A13071D27`.
- **Authenticode signing is not configured.** SHA-256 verifies file integrity, not publisher identity. Do not treat the temporary CI artifact as a signed or published production installer.

## Other open Draft PRs

These are older, separate proposals and were not needed for the integrated feature stack:

| PR | Current decision |
|---|---|
| [#9 and #10](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pulls) | Historical documentation snapshots; superseded by this status file. |
| [#11](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/11) | Old hardening snapshot conflicts with canonical Alembic migration history; do not merge unchanged. |
| [#12](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/12) | Old security/backup snapshot is superseded in relevant areas and risks regressions; do not merge unchanged. |
| [#14](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/14) | Overlaps merged hardening and uses conflicting migration history; port only an isolated improvement proven missing from main. |

## Remaining V1 software-acceptance work

**The automated acceptance gate passed, but Local V1 is not yet declared fully software-accepted or production-ready.**

1. **Two-client LAN acceptance:** run two disposable Windows VMs/test PCs on an isolated Private LAN, one server and one client. Verify client join, HTTPS trust and rejection of untrusted certificates, separate account/role boundaries, synthetic CRUD from both clients, simultaneous inventory/financial updates, disconnect/reconnect and server restart. The single-machine GitHub runner does not replace this test.
2. **Backup/recovery edge cases:** run a restore into a separate disposable VM/database and verify records, attachments and audit history; test wrong-key, corrupted, truncated and interrupted restores and confirm rollback preserves the original data.
3. **Windows lifecycle:** clean install, first-run, launch, uninstall and service restart passed on CI. Still verify a full OS reboot and upgrade/repair behavior without data loss.
4. **UI/localization/accessibility review:** manually review Arabic RTL and implemented English LTR flows, keyboard navigation/focus, display scaling, error/empty states and critical workflows. FlaUI has verified the login window and accessible controls, not every screen.
5. **Release hardening:** complete manual security/recovery review, configure Authenticode signing, verify the final release manifest and publish a deliberate versioned production release.

Use synthetic owners, animals and financial data in all software QA. A real clinic pilot, clinic-owner sign-off, real patient data and live clinical sign-off are **not** software-completion requirements; they are separate operational rollout decisions.

## Remaining product work

- Consent and emergency workflows: versioned forms, signer/time/action audit, withdrawal history, emergency contacts and escalation.
- Clinic-branded A4 invoices/receipts/reports, print preview, PDF generation and Arabic RTL layout.
- Server/connection status and backup/restore operator UX.
- Broader Arabic/English localization, keyboard accessibility and consistent screen polish.

Species-specific clinical decision support/reference content is **outside the agreed scope**.

## V2 boundary

Cloud backup, R2/Supabase integration, Local/Cloud synchronization and Android are separate V2 work. They are not prerequisites for Local Windows V1.
