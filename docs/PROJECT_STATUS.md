# Vet_Med — Current Project Status

**Snapshot:** 2 January 2027  
**Canonical repository:** [mahmoudfarhatwork-hub/Ved_Med](https://github.com/mahmoudfarhatwork-hub/Ved_Med)  
**Application feature-stack SHA:** `69959412cefa65f498bf03424952ec91437cd2c3`  
**Version alignment:** `0.5.0` — PR #21 merged; exact candidate passed workflow #165 (16/16).  
**Current follow-up:** V1 final acceptance improvements are being developed on `feature/v1-final-acceptance` and still require CI/review.

> This file is the current status source of truth. Historical PR snapshots and earlier status documents must not override this record.

## Integration status

**All three V1 feature PRs are merged into `main` in dependency order. No force-push was used.**

| PR | Feature | Merge commit | Result |
|---|---|---|---|
| [#20 — owner/pet duplicate reconciliation](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/20) | Reversible owner/pet reconciliation, pagination and audit history | `a014553d3d1741c28f39db53b44dfe3b26fbfa2c` | Merged into #19 |
| [#19 — invoice stock returns and safe voids](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/19) | Append-only physical returns, guarded voids and stock accounting | `bb28924b9efe2f9bf950083b53c80983b34f5b6d` | Merged into #18 |
| [#18 — clinic onboarding, LAN discovery and server migration](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/18) | First-admin/staff setup, private-LAN discovery and guarded server migration | `69959412cefa65f498bf03424952ec91437cd2c3` | Merged into `main` |

All three feature PRs are closed and merged. PR #21 then aligned desktop, Tauri, Rust and FastAPI metadata to `0.5.0`; it was merged after workflow #165 passed on its exact head SHA. The current follow-up branch adds recovery tests/retention, server diagnostics, desktop print previews and RTL refinements; these changes are not yet merged.

## Automated acceptance on main

<badge color="success">Passed — 16/16 jobs</badge>

[Workflow run #163 — integrated application stack](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53273409833)  
[Workflow run #165 — version-aligned `0.5.0` candidate](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/53275795981)

- Run #163 tested the integrated application SHA `69959412cefa65f498bf03424952ec91437cd2c3` on `main`; all 16 jobs passed.
- Run #165 tested version-aligned candidate SHA `173993683cd6f69485c92f3a39ebd97ab8cb7474`; all 16 jobs passed, including a fresh Windows Server 2022 NSIS build/install/launch/uninstall/first-run and candidate artifact upload.
- PR #21 merged the tested `0.5.0` version metadata into `main`. The current follow-up branch still needs its own full CI run.
- Python 3.12 and 3.14 backend regression/migration suites and branch coverage passed.
- PostgreSQL 17 migrations, runtime-role isolation, inventory/finance concurrency and encrypted backup/restore passed.
- Frontend typecheck/build, npm dependency audit, Python and Rust dependency audits, CodeQL and full-history secret scanning passed.
- Windows NSIS build, install, launch, uninstall, clean first-run provisioning and service recovery passed.
- The Windows first-run test verified PostgreSQL 17 installation, migrations through `0020_entity_reconciliation`, the DML-only `vetmed_app` runtime role, local HTTPS API readiness and service recovery after restart. The CI runner was Windows Server 2022, not a pair of Windows 10/11 client machines.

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

1. **Two-client LAN acceptance:** run two disposable Windows VMs/test PCs on an isolated Private LAN, one server and one client. Verify discovery/join, trusted and rejected TLS roots, separate roles, synthetic CRUD, concurrent inventory/finance, disconnect/reconnect and server OS restart. `run-shared-clinic-lan.py` tests two sessions in one process; it does not replace this test.
2. **Backup/recovery edge cases:** the current follow-up branch adds automated tests for wrong-key/corrupt/truncated backups, interrupted restore rollback, restored audit data and safe verified retention. CI must pass these tests; a separate disposable PostgreSQL VM restore drill still remains.
3. **Windows lifecycle:** clean install, first-run, launch, uninstall and service restart passed on Windows Server 2022 CI. Still verify native Windows 10/11 client behavior, full OS reboot, upgrade/repair and data retention.
4. **UI/localization/accessibility review:** the follow-up branch adds server component diagnostics and dedicated medical/invoice print-preview screens with RTL rules. Full manual review remains: scaling/resolutions, keyboard/focus, screen-reader names, contrast, all loading/empty/error/permission states and destructive-action feedback. Existing FlaUI coverage is limited to login.
5. **Release hardening:** complete manual security/recovery review, configure Authenticode signing, verify the final release manifest and publish a deliberate versioned production release.

Use synthetic owners, animals and financial data in all software QA. A real clinic pilot, clinic-owner sign-off, real patient data and live clinical sign-off are **not** software-completion requirements; they are separate operational rollout decisions.

## Remaining product work

- Consent and emergency workflows: versioned forms, signer/time/action audit, withdrawal history, emergency contacts and escalation.
- Final clinic-branded A4 template refinement, print fidelity and PDF review after the new preview UI is validated.
- Restore operator UX remains offline/script-led; the new status screen is pending CI and review.
- Broader Arabic/English localization, keyboard accessibility and consistent screen polish.

Species-specific clinical decision support/reference content is **outside the agreed scope**.

## V2 boundary

Cloud backup, R2/Supabase integration, Local/Cloud synchronization and Android are separate V2 work. They are not prerequisites for Local Windows V1.
