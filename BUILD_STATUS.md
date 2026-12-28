# Vet_Med — Current Build & Acceptance Status

**Snapshot:** 28 December 2026  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Source version:** `0.4.21` candidate; no final release.

> For exact branch heads, CI runs, security findings and merge decisions, use [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md). This file is a short index, not a second status database.

## Release decision

**Not released.** The canonical repository has zero published GitHub Releases and 17 draft/test-build releases. The historical `v0.4.20` release belongs to the source repository and has not been migrated here. The `0.4.21` candidate is not a production installer and is not Authenticode-signed.

## Current feature stack

- **PR #18:** head `d44f1c0ed74517e0b1dd1d581da78b5a46f2155e`, run [#52357569889](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357569889): 14/15 jobs passed; Windows clean first-run provisioning is active.
- **PR #19:** head `1dcde32c5995db2edda4d72cd4aef32966cce7e1`, run [#52357647107](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357647107): 14/15 jobs passed; Windows clean first-run provisioning is active.
- **PR #20:** head `383f3742fa021a03d5aa2c78fba3f2d085b7333c`, run [#52357700589](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357700589): 14/15 jobs passed; Windows NSIS build is active.

All three exact heads passed backend tests on Python 3.12/3.14, branch coverage, CodeQL, Gitleaks, PostgreSQL 17 migration/concurrency/backup-restore, Python/npm/Rust dependency audits and frontend quality. On #18 and #19, Windows NSIS build and install/launch/uninstall smoke tests also passed. Their first-run provisioning jobs remain active; #20's installer build remains active.

The first two failed #18 runs are superseded: they exposed test-fixture issues that were corrected before current runs. See the status file for details.

## Other open Draft PRs

- #9 and #10: documentation snapshots superseded by the current status file.
- #11: old hardening snapshot conflicts with canonical Alembic revision history; do not merge unchanged.
- #12: old backup/security snapshot is superseded and risks regressing newer code.
- #14: old upload/login hardening overlaps main and PR #16; its alternate migration conflicts with canonical history.

## Required path to V1

1. Finish exact-head Windows first-run validation for #18–#20.
2. Complete physical two-PC LAN migration/cutover and external USB restore/recovery checks.
3. Merge #18 → #19 → #20 only after both automated and field acceptance.
4. Complete consent/emergency workflows, branded reports/PDF, admin/backup UX, localization/accessibility and final security/lifecycle checks.
5. Build from final main SHA, verify installer checksum, publish manifest and sign with Authenticode.

## Validation boundaries

CI does not prove a real two-PC clinic LAN migration or external USB restore. No remote Windows desktop was connected during this review, so no physical two-PC acceptance is claimed. Use synthetic data in all test environments.

V2 (cloud backup, R2/Supabase, synchronization and Android) is separate from Local Windows V1. Species-specific clinical decision support is outside the agreed scope.
