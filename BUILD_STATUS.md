# Vet_Med — Current Build & Acceptance Status

**Snapshot:** 28 December 2026  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Source version:** `0.4.21` candidate; no final release.

> For exact branch heads, CI runs, security findings and merge decisions, use [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md). This file is a short index, not a second status database.

## Release decision

**Not released.** The canonical repository has zero published GitHub Releases and 17 draft/test-build releases. The historical `v0.4.20` release belongs to the source repository and has not been migrated here. The `0.4.21` candidate is not a production installer and is not Authenticode-signed.

## Current feature stack

- **PR #18:** head `d44f1c0ed74517e0b1dd1d581da78b5a46f2155e`, run [#52357569889](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357569889): **16/16 jobs passed**, including Windows NSIS build, install/launch/uninstall and clean first-run provisioning.
- **PR #19:** head `1dcde32c5995db2edda4d72cd4aef32966cce7e1`, run [#52357647107](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357647107): **16/16 jobs passed**, including Windows NSIS build, install/launch/uninstall and clean first-run provisioning.
- **PR #20:** current head `44577be9e468198256a5ae6fe54856f66db9570b`, run [#52360940492](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52360940492): pagination/truncation fix and 3,002-record regression test added; latest run is in progress. Previous head run #52357700589 passed 16/16, but does not validate this fix.

PRs #18 and #19 passed exact-head backend tests on Python 3.12/3.14, branch coverage, CodeQL, Gitleaks, PostgreSQL 17 migration/concurrency/backup-restore, Python/npm/Rust dependency audits, frontend quality and Windows install/launch/uninstall/clean-first-run tests (16/16 each). PR #20's previous head passed the same 16/16 gate, but its new pagination correction is being retested on head `44577be9...` in run #52360940492.

The first two failed #18 runs are superseded: they exposed test-fixture issues that were corrected before current runs. See the status file for details.

## Other open Draft PRs

- #9 and #10: documentation snapshots superseded by the current status file.
- #11: old hardening snapshot conflicts with canonical Alembic revision history; do not merge unchanged.
- #12: old backup/security snapshot is superseded and risks regressing newer code.
- #14: old upload/login hardening overlaps main and PR #16; its alternate migration conflicts with canonical history.

## Required path to V1

1. Finish the latest exact-head CI run for PR #20's duplicate-candidate pagination fix.
2. Merge the stacked PRs in reverse dependency order: #20 into #19, #19 into #18, then #18 into `main`, with a fresh exact-head workflow after each stack update.
3. Complete the software acceptance checklist using synthetic data, including the two-disposable-Windows-VM isolated-LAN test (server + client), TLS trust, roles, concurrent finance/inventory updates, disconnect/reconnect and server restart.
4. Complete isolated encrypted-backup restore and clean Windows lifecycle checks, then finish UI/accessibility and security review.
5. Build from the final main SHA, verify installer checksum/manifest and sign with Authenticode.

Real-clinic owner sign-off, real patient data, printers/peripherals and live-clinic workflows are optional operational rollout checks, not requirements for software completion.

## Validation boundaries

CI does not prove a real two-PC clinic LAN migration or external USB restore. No remote Windows desktop was connected during this review, so no physical two-PC acceptance is claimed. Use synthetic data in all test environments.

V2 (cloud backup, R2/Supabase, synchronization and Android) is separate from Local Windows V1. Species-specific clinical decision support is outside the agreed scope.
