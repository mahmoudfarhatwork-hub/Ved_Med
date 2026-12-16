# Baseline status — 0.4.21 candidate

**Last reviewed:** 16 December 2026  
**Repository:** mahmoudfarhatwork-hub/Ved_Med  
**Current main SHA:** 8c510d29026649b600f1e8b0235ffc21563dfb6d

This file supersedes the original 0.4.11 source-import baseline (22 November 2026). The old migration 0006_invoice_clinic_snapshot, archive SHA, and initial source-import workflow are historical and do not describe the current repository.

## Current verified facts

- main contains the Local V1 desktop/server source snapshot and the Windows setup/client-join scripts.
- The current main SHA has no recorded Actions run in this repository; the main branch also has no .github/workflows directory.
- Official published Windows installer remains v0.4.20 in the primary repository. 0.4.21 is an unreleased source candidate.
- No PR is open in this secondary repository. See GITHUB_PR_AUDIT_AR.md.
- PR #4 branch contains cloud/sync work not present in current main, but it is closed, unmerged, and 215 commits ahead / 3 behind main. Do not merge it wholesale.
- The primary repository PR #29 remains open Draft for Cloud/Hybrid integration; it is not merge-ready.

## Not yet accepted

- Full clean Windows first-run and OS reboot recovery on the exact release candidate.
- Physical multi-PC LAN acceptance.
- Independent encrypted backup restore drill to staging/media.
- Live Cloud API + Supabase Database + Private Storage end-to-end.
- R2 provisioning/migration/restore where required.
- Hybrid inbox apply, conflict resolution, attachment synchronization, safe cutover/rollback.
- Clinic owner acceptance and commercial code signing.

## Provenance rule

Record source SHA, test-mirror SHA, workflow URL, artifact SHA-256, and the file-comparison scope separately. A successful run on a test-mirror commit is not automatically proof that a later Primary main commit or a secondary repository snapshot is identical.