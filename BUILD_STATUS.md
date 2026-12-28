# Vet_Med — Current Build & Acceptance Status

**Snapshot:** 28 December 2026  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Main commit:** `2ac5cdbbcf32801dea432b46a949097ff184010d`  
**Main tree:** `8bf16b23d4af9e3fc5e095785c612dd179960c71`  
**Source version:** `0.4.21` candidate; no final release.

> For all branch heads, exact CI run IDs, security findings and merge decisions, use [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md). This file is a brief index, not a second independent status database.

## Release decision

**Not released.** The canonical repository has zero published GitHub Releases and 17 draft/test-build releases. The historical `v0.4.20` published release is in the source repository and has not been migrated to this canonical repository. The `0.4.21` candidate is not a production installer and is not Authenticode-signed.

## Current feature pipeline

- **PR #18:** clinic onboarding, LAN discovery and server migration. A security fix now binds UDP discovery sockets to concrete private IPv4 interfaces instead of `0.0.0.0`; regression tests were added. The latest PR workflow is pending at this snapshot; its rescan is not yet verified.
- **PR #19:** invoice stock returns and safe voids. It is stacked on #18 but is currently divergent/dirty (24 commits ahead, 4 behind the new base). It must be rebuilt on the latest #18 head.
- **PR #20:** reversible owner/pet duplicate reconciliation. It is stacked on #19 but must be retested after #19 is rebuilt.

The previous recorded runs each reported 16/16 jobs successful (#18 run 52249847343, #19 run 52250156640, #20 run 52253461491). Those runs validate older SHAs and branch bases only; they are not proof that the current edited stack passes.

## Other outstanding Draft PRs

- #9 and #10: documentation snapshots; their status text is historical/superseded.
- #11: old production-hardening snapshot with a conflicting Alembic revision `0016_staff_user_roles`; do not merge as-is.
- #12: old security/backup snapshot superseded in relevant areas by newer main-branch code; do not merge as a tree snapshot.
- #14: old upload/login hardening; login throttling is covered by merged PR #16, upload body limits already exist on main, and its alternate migration `0016_login_attempt_indexes` conflicts with canonical migration history.

## Required path to V1

1. Complete #18 security review and CI on its latest commit.
2. Reconstruct/rebase #19 on #18 and rerun full acceptance.
3. Rebase #20 on #19 and rerun full acceptance.
4. Merge in dependency order only when each exact head passes.
5. Complete consent/emergency workflows, branded reports/PDF, admin/backup UX, localization/accessibility and final security/lifecycle/recovery checks.
6. Build and verify a final installer from the final main SHA, publish checksums and sign it with Authenticode.

## Validation boundaries

Automated CI does not prove a real two-PC clinic LAN migration or external USB restore. No remote Windows device was connected during this review, so no GUI-level or physical two-PC acceptance is claimed. Use synthetic data for all test and recovery exercises.

V2 (cloud backup, R2/Supabase, synchronization and Android) is separate from Local Windows V1. Species-specific clinical decision support is outside the agreed project scope.
