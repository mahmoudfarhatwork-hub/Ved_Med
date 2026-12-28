# Vet_Med — Current Build & Acceptance Status

**Snapshot:** 28 December 2026  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Main commit at snapshot:** `78e3e543911077569b6a7ef266ec73c369fba59b`  
**Source version:** `0.4.21` candidate; no final release.

> For exact branch heads, CI runs, security findings and merge decisions, use [docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md). This file is a brief index, not a second independent status database.

## Release decision

**Not released.** The canonical repository has zero published GitHub Releases and 17 draft/test-build releases. The historical `v0.4.20` release is in the source repository and has not been migrated here. The `0.4.21` candidate is not a production installer and is not Authenticode-signed.

## Current feature pipeline

- **PR #18:** clinic onboarding, LAN discovery and server migration. The security change binds discovery sockets to concrete private IPv4 interfaces and rejects public/loopback/link-local/multicast binds. Current head: `b08bbeddc8ab8bf1b63d4703d8533738d811f844`. Two defects in successive test fixtures were fixed; the latest head has no current CI result yet. Previous run #52355953418 failed on the earlier SHA `fb418130...` with 288 passed and 1 failed due to closing the asyncio loop before closing UDP transports.
- **PR #19:** invoice stock returns and safe voids. It is stacked on #18 but remains dirty/diverged (24 commits ahead, 4 behind common merge base). Reconstruct/rebase it on the latest accepted #18 head.
- **PR #20:** reversible owner/pet duplicate reconciliation. It is stacked on #19 but must be rebased and retested after #19 is rebuilt.

Earlier runs #52249847343, #52250156640 and #52253461491 each reported 16/16 jobs successful on older SHAs and branch bases. They do not validate the current stacked heads.

## Other outstanding Draft PRs

- #9 and #10: documentation snapshots superseded by the current status file.
- #11: old hardening snapshot conflicts with the canonical Alembic revision sequence; do not merge unchanged.
- #12: old backup/security snapshot is superseded and risks regressing newer code.
- #14: old upload/login hardening overlaps main and PR #16; its alternate migration conflicts with canonical history.

## Required path to V1

1. Validate #18 on its exact latest head and review current security findings.
2. Reconstruct/rebase #19 on #18 and rerun full acceptance.
3. Rebase #20 on #19 and rerun full acceptance.
4. Merge in dependency order only after exact-head CI and the documented field-acceptance gates pass.
5. Complete consent/emergency workflows, branded reports/PDF, admin/backup UX, localization/accessibility and final security/lifecycle/recovery checks.
6. Build from final main SHA, verify installer checksums, publish a manifest and sign with Authenticode.

## Validation boundaries

Automated CI does not prove a real two-PC clinic LAN migration or external USB restore. No remote Windows device was connected during this review, so no GUI-level or physical two-PC acceptance is claimed. Use synthetic data for all test and recovery exercises.

V2 (cloud backup, R2/Supabase, synchronization and Android) is separate from Local Windows V1. Species-specific clinical decision support is outside the agreed scope.
