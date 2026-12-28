# Vet_Med — Current Project Status

**Snapshot:** 28 December 2026  
**Canonical repository:** [mahmoudfarhatwork-hub/Ved_Med](https://github.com/mahmoudfarhatwork-hub/Ved_Med)  
**Current main:** `78e3e543911077569b6a7ef266ec73c369fba59b`  
**Source version:** `0.4.21` candidate; not a final release.

> This file is the current status source of truth. Older baseline and audit documents are historical evidence; they must not override this snapshot.

## Release state

- The canonical repository currently has **no published GitHub Release** and no production tag.
- The canonical repository has 17 draft/test-build releases. Do not treat them as production releases or promote their installers.
- `v0.4.20` is the latest historical published release in the source repository; its tags and binary assets have not been migrated to this canonical repository.
- `0.4.21` remains a candidate, not a released installer. The candidate artifact/checksum in older documents are historical and its retention window may have expired.
- The candidate installer is not Authenticode-signed. SHA-256 verifies file integrity, not publisher identity.

See [the release migration manifest](../RELEASE_MANIFEST.md) for the source tag and asset fingerprints.

## Main-branch changes already merged

- **PR #13** — historical release/tag migration manifest. Merged on 28 December 2026; this records provenance only and does not create tags, releases or transfer EXE assets.
- **PR #16** — login-throttling hardening. Merged on 24 December 2026, including deterministic PostgreSQL advisory locks, bounded retention/pruning, no failed-attempt row growth for successful or already-blocked requests, and Alembic revision `0017_login_throttle_indexes`.
- Current main contains bounded upload request-body middleware, backup/restore safeguards, inventory package-unit conversions and anesthesia/visit deletion protection. Do not re-import older snapshots without a file-level comparison.

## Current feature PR pipeline

The three feature PRs are **stacked** and must be validated in dependency order. Old green runs are not acceptance of new heads.

| PR | Current branch/base | Current state | Evidence and remaining work |
|---|---|---|---|
| [#18 — clinic onboarding, LAN discovery and server migration](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/18) | `feat/tokenless-first-admin-staff-profiles` → `main` | Draft; not merged | Current head: `b08bbeddc8ab8bf1b63d4703d8533738d811f844`. The discovery listener now binds concrete private IPv4 interfaces only; explicit public, loopback, link-local, multicast, unspecified and non-IPv4 addresses are rejected. Added tests for interface binding and invalid address rejection. Run #52355046453 failed on earlier SHA `c1fdb6...` because the test passed invalid port 0. Run #52355953418 failed on earlier SHA `fb418130...` because the test closed UDP transports after `asyncio.run` had already closed the event loop. Both test defects have been corrected on the current head, but no CI result has been recorded on `b08bbed...` yet. |
| [#19 — invoice stock returns and safe voids](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/19) | `feat/invoice-stock-returns` → `feat/tokenless-first-admin-staff-profiles` | Draft; not merged | Head: `d314eef6b6ff3fd9aa1f58a3334f5e28fab81c36`. Still divergent/dirty against its new base: 24 commits ahead and 4 behind the common merge base. It must be reconstructed/rebased on the latest #18 head and fully retested. Previous run #52250156640 (16/16) predates this base change. |
| [#20 — reversible owner/pet duplicate reconciliation](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/20) | `feat/owner-pet-reconciliation` → `feat/invoice-stock-returns` | Draft; not merged | Head: `33054ead154d432b503bc05c99c2b9e3d56b06ed`. It is stacked on #19 (23 commits ahead, 0 behind), but its previous 16/16 run #52253461491 used the old base. Rebase and rerun after #19 is reconstructed. |

### Current PR #18 check evidence

- CodeQL passed on run #52355953418, but the same overall workflow failed because backend tests failed on the earlier SHA `fb418130...`.
- The two failed test jobs each reported **288 passed, 1 failed**. Branch coverage was 77.92%, above the configured 75% threshold; coverage was not the failure.
- The corrected current head is `b08bbedd...`. Its check-runs/status APIs currently show no completed result. Do not claim this head passed CI or security scanning.
- The Windows NSIS job was skipped in the failed run because its prerequisite gates failed; no current Windows installer acceptance is evidenced.

## Other open Draft PRs

| PR | Review decision |
|---|---|
| #9 and #10 | Historical documentation snapshots; superseded by this status file. Do not merge stale status claims. |
| #11 | Old production-hardening snapshot introduces `0016_staff_user_roles`, conflicting with canonical migration history (`0016_login_attempt_ip_index`, `0017_login_throttle_indexes`, then `0018_user_profile_details`). Do not merge unchanged. |
| #12 | Old security/backup snapshot is superseded in relevant areas by newer main-branch code; merging it as a tree snapshot risks regression. |
| #14 | Old upload/login hardening is superseded by merged PR #16 and middleware already in main. Its alternate `0016_login_attempt_indexes` conflicts with canonical migration history. Port only a demonstrably missing, isolated improvement. |

## Merge policy

1. Validate PR #18 on its exact current head. Review unresolved CodeQL threads and every failed job, not only the overall conclusion.
2. Rebuild PR #19 on the accepted #18 head while preserving the invoice-return migration, tests, UI and PostgreSQL acceptance checks.
3. Rebase PR #20 on the rebuilt #19 head.
4. Run the full acceptance workflow on the exact current SHA of each stacked PR.
5. Merge only in dependency order after all declared merge gates and field acceptance requirements are met. Do not force-merge a dirty branch.

## V1 completion gates

**Automated validation**
- Exact-head Python 3.12/3.14 backend tests, migrations, branch coverage, CodeQL, secret/dependency scans.
- PostgreSQL 17 migration/immutability, concurrency and encrypted backup/restore.
- Windows installer, first-run, service recovery and clean upgrade/uninstall checks.

**Real-environment validation not yet evidenced**
- Two separate Windows machines on a private LAN, including discovery/join and server migration/cutover.
- Power-loss/reboot recovery and restore from external USB media to an isolated target.
- Printer/peripheral and clinic-owner/field acceptance.
- No remote Windows device was connected during this review. No GUI-level or physical two-PC test is claimed.

**Release**
- Fresh release workflow from the final main SHA.
- Verified installer checksum and manifest.
- Authenticode signing and publisher identity verification before production distribution.

## Remaining V1 roadmap

1. Finish PR #18 clinic setup/LAN/server migration.
2. Complete PR #19 invoice-linked stock returns and safe voids.
3. Complete PR #20 reversible owner/pet duplicate reconciliation.
4. Consent and emergency workflows: versioned forms, signer/time/action audit, withdrawal history, contacts and escalation.
5. Clinic-branded A4 invoices/receipts/reports, print preview, PDF and Arabic RTL layout.
6. Server/connection status, backup/restore operator UX, Arabic/English localization, keyboard accessibility and consistent screens.
7. Final security review, migrations, failure recovery, clean Windows lifecycle tests, final installer and release evidence.

Species-specific clinical decision support/reference content is **outside the agreed scope**.

## V2 boundary

Cloud backup, R2/Supabase integration, Local/Cloud synchronization and Android are separate V2 work. They are not prerequisites for Local Windows V1.
