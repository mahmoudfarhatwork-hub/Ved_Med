# Vet_Med — Current Build & Acceptance Status

**Snapshot:** 2 January 2027  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Integrated feature-stack SHA:** `69959412cefa65f498bf03424952ec91437cd2c3`  
**Source version:** `0.5.0` candidate; PR #21 merged after run #165 passed 16/16.  
**Current follow-up:** `feature/v1-final-acceptance` adds backup recovery/retention tests, server diagnostics and A4 print previews; validation pending.

## Automated acceptance result

<badge color="success">Passed — 16/16 jobs</badge>

[Run #163 — main branch](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53273409833)

Run #163 passed all 16 jobs for the integrated feature stack. Run #165 passed all 16 jobs for the `0.5.0` version-aligned candidate, including Windows Server 2022 installer build/install/launch/uninstall/first-run. The final acceptance updates on `feature/v1-final-acceptance` are separate and have not yet passed CI.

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

## `0.5.0` installer candidate

Run #165 produced Actions artifact `vet-med-v1-installer-165` with `Vet med_0.5.0_x64-setup.exe` and `Vet-med-release-manifest.txt`.

Installer SHA-256: `8D47FF5C2F0E4B0B468DECE549500573C58F1FA0BA8CE7ADBA7EDCE65DF188FF`.

The temporary artifact expires **9 January 2027**. The installer is **not Authenticode-signed**. The repository has **0 published GitHub Releases and 17 draft/test-build releases**; this candidate is not a production release.

## Remaining before V1 software acceptance/release

1. Two disposable Windows VMs/test PCs on an isolated Private LAN: server/client join, TLS trust and rejection, separate roles, synthetic CRUD, concurrent finance/inventory operations, disconnect/reconnect and restart.
2. Separate disposable-DB/VM backup restore with record/file/audit verification, wrong-key/corrupt/truncated/interrupted restore tests and rollback.
3. Full Windows OS reboot and upgrade/repair-with-data-preservation checks; the current CI already passed clean install, first-run, launch, uninstall and service recovery.
4. Manual UI/localization/accessibility review across critical screens and workflows.
5. Final manual security/recovery review, Authenticode signing, release manifest verification and a deliberate production release.

Consent/emergency workflows and broader RTL/accessibility polish remain product work. The current follow-up branch adds verified backup retention, component-level server status and dedicated medical/invoice print-preview screens; pending CI and manual validation. Species-specific clinical decision support is out of scope.

Real-clinic pilot approval, real patient data, printers/peripherals and live-clinical sign-off are operational rollout checks, not requirements for software completion. V2 cloud features and Android remain separate from Local Windows V1.
