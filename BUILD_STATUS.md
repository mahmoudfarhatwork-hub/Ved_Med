# Vet_Med — Current Build & Acceptance Status

**Snapshot:** 2 January 2027  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Application integration SHA validated by run #163:** `69959412cefa65f498bf03424952ec91437cd2c3`  
**Source version:** `0.5.0` proposed release; version alignment is pending CI validation on this branch.

## Automated acceptance result

<badge color="success">Passed — 16/16 jobs</badge>

[Run #163 — main branch](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53273409833)

The exact application integration commit `69959412cefa65f498bf03424952ec91437cd2c3` passed all 15 validation jobs and the final V1 automated acceptance gate. There were no failed jobs. Subsequent main-branch commits only refreshed documentation; no application source changed.

Passed areas include:
- Backend regressions/migrations on Python 3.12 and 3.14; Python branch coverage.
- PostgreSQL 17 migrations, DML-only runtime-role isolation, inventory/finance concurrency and encrypted backup/restore.
- Frontend typecheck/build, npm/Python/Rust dependency audits, CodeQL and full-history secret scanning.
- Windows NSIS build, install, UI launch, uninstall/data-preservation smoke test and clean first-run provisioning.
- Windows first-run installed the isolated PostgreSQL 17 service, upgraded the schema through `0020_entity_reconciliation`, configured the restricted `vetmed_app` role and local HTTPS API, and passed API/database readiness and service-restart recovery.

The combined pre-main stack also passed its exact-head workflow in [run #162](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53271964335).

## Integrated feature stack

| PR | Feature | State |
|---|---|---|
| [#20](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/20) | Reversible owner/pet duplicate reconciliation | Merged |
| [#19](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/19) | Invoice stock returns and safe voids | Merged |
| [#18](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/18) | Clinic onboarding, private-LAN discovery and secure server migration | Merged |

## Previous installer artifact (0.4.21)

Run #163 predates the version bump and produced the previous Actions artifact `vet-med-v1-installer-163` with:
- `Vet med_0.4.21_x64-setup.exe`
- `Vet-med-release-manifest.txt`

Installer SHA-256: `FAF3FF05E01DDE29C83D395B635E0AD09595A544F8FE6198A33AF47A13071D27`.

This is the previous `0.4.21` installer, not a `0.5.0` build. No `0.5.0` installer exists until this branch passes CI and is merged. The artifact is temporary and expires **9 January 2027**. The installer is **not Authenticode-signed**. The repository has **0 published GitHub Releases and 17 draft/test-build releases**; this candidate is not a production release.

## Remaining before V1 software acceptance/release

1. Two disposable Windows VMs/test PCs on an isolated Private LAN: server/client join, TLS trust and rejection, separate roles, synthetic CRUD, concurrent finance/inventory operations, disconnect/reconnect and restart.
2. Separate disposable-DB/VM backup restore with record/file/audit verification, wrong-key/corrupt/truncated/interrupted restore tests and rollback.
3. Full Windows OS reboot and upgrade/repair-with-data-preservation checks; the current CI already passed clean install, first-run, launch, uninstall and service recovery.
4. Manual UI/localization/accessibility review across critical screens and workflows.
5. Final manual security/recovery review, Authenticode signing, release manifest verification and a deliberate production release.

Consent/emergency workflows, clinic-branded A4/PDF documents, backup/server operator UX and broader RTL/accessibility polish remain product work. Species-specific clinical decision support is out of scope.

Real-clinic pilot approval, real patient data, printers/peripherals and live-clinical sign-off are operational rollout checks, not requirements for software completion. V2 cloud features and Android remain separate from Local Windows V1.
