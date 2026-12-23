# Vet_Med — Build & Acceptance Status

**Snapshot:** 23 December 2026  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Main commit:** `8c906dfe0716057df7e554848f886c13f41937e3`  
**Main tree:** `426d7938aa723bbc8e82ecc75ab1951c87a54cc9`  
**V1 automated source acceptance:** PASS (11/11 jobs)  
**Canonical-repository CI rerun:** BLOCKED before runner allocation  
**Real-clinic field acceptance:** PENDING  
**Decision:** V1 is an automated-acceptance candidate, not approved to replace the clinic's existing system or to process real patient records yet.

## 1. Canonical repository and provenance

- The canonical repository is `mahmoudfarhatwork-hub/Ved_Med`.
- PR #15 imported and merged the verified V1 readiness source tree from `veterinarydev-png/Ved_Med`.
- Canonical merge PR: [#15 — Import verified Vet_Med V1 readiness snapshot](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/15).
- Source PR: [veterinarydev-png/Ved_Med#40](https://github.com/veterinarydev-png/Ved_Med/pull/40).
- Source commit: `868075cecaeb447def4de03b348002cdfed022f0`.
- The source PR #40 head tree and canonical `main` tree were compared and are identical: `426d7938aa723bbc8e82ecc75ab1951c87a54cc9`.
- Canonical PR #15 merge commit: `8c906dfe0716057df7e554848f886c13f41937e3`.
- No force-push was used. The source repository and its PR history were retained as provenance.

## 2. Automated acceptance evidence

The exact source commit whose complete tree now matches canonical `main` passed the full acceptance workflow:

- [Source Actions run #50796213062](https://github.com/veterinarydev-png/Ved_Med/actions/runs/50796213062)
- Result: **11/11 jobs succeeded**.
- Backend regression: **239/239 passed on Python 3.12** and **239/239 passed on Python 3.14**.
- Frontend TypeScript/typecheck/production build and npm dependency audit: passed.
- Python dependency audit: passed.
- PostgreSQL 17 migrations, immutable-ledger checks and restricted runtime-role isolation: passed.
- PostgreSQL 17 inventory/finance concurrency: passed.
- PostgreSQL 17 encrypted backup and restore: passed.
- Windows Server 2025 unrelated-PostgreSQL protection: passed.
- Windows NSIS installer build, install, launch, uninstall and clean first-run provisioning: passed.
- Aggregate V1 acceptance gate: passed.

This evidence applies to the same file tree now on canonical `main`, but the successful run was executed from the source repository, not from the canonical account.

### Canonical CI status

The canonical repository's PR #15 workflow attempt (#51390280746) failed before allocating any runner. Every job reported `runner_id=0` and an empty steps list. This is an Actions runner-allocation/infrastructure blockage, **not a test failure**, but it also means the canonical repository itself has not yet completed a fresh run.

## 3. Current security follow-up — not merged

PR [#16 — Serialize login throttling and prevent 429 attempt growth](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/16) is intentionally Draft.

It proposes:
- PostgreSQL transaction advisory locks around account/IP throttle checks.
- No login-attempt rows for successful logins.
- No extra rows for requests already blocked with HTTP 429.
- Pruning of failed-attempt rows outside the 15-minute throttle window.
- Composite indexes and Alembic migration `0017_login_attempt_throttle_indexes`, following current `0016_login_attempt_ip_index`.

Why it remains unmerged:
- Its canonical CI attempt (#51393798224) also failed before runner allocation (`runner_id=0`, no steps).
- The proposed migration and the live-login concurrency behavior still need real PostgreSQL 17 tests on this branch.
- PR #11 staff-role work and old PR #14 both contain competing Alembic revision `0016` definitions. Do not merge either old PR as-is.

## 4. Installer and release status

- The successful source run #50796213062 produced artifact `vet-med-v1-installer-97` (Artifact ID `17435054347`).
- The artifact is a CI candidate from the same tree as canonical `main`; it is not a published release.
- The repository currently has draft test-build releases only; no published production release is established by this audit.
- Code signing/publisher identity must be checked on the exact candidate installer before distribution. A SHA-256 checksum proves integrity, not publisher identity.

## 5. Remaining software-review limits

The 11-job workflow is substantial, but it is not a complete line-by-line audit of every legacy source file. Current evidence does not prove:
- a full static-analysis/security suite such as CodeQL/SAST across all application code;
- a documented coverage threshold;
- long-duration load/soak behavior;
- full production threat-model review or external penetration test.

npm/pip audits do not cover all backend application logic or native dependencies.

## 6. Real-clinic field acceptance — still mandatory

GitHub-hosted CI cannot prove the following. Keep the clinic's existing system as the source of truth until these are completed with synthetic/test records and signed off:

1. Install and restart on the actual server PC and each intended client PC.
2. Validate the real two-PC private LAN: concurrent edits, temporary disconnection/reconnection, server restart and recovery.
3. Restore an encrypted backup to physically separate media/device and verify records **and all attachments**.
4. Validate the clinic's printers/peripherals and actual doctor/reception workflows.
5. Run a controlled parallel period while the existing system remains authoritative.
6. Obtain clinic-owner/doctor sign-off before switching the clinic's primary system.

Use [VET_MED_FIELD_ACCEPTANCE_CHECKLIST.md](VET_MED_FIELD_ACCEPTANCE_CHECKLIST.md). Do not commit real patient-identifying data to GitHub issues, test fixtures or Actions artifacts.

## 7. V2 boundary

Cloud/hybrid synchronization, remote management and Android are separate V2 scope. They are not included in this V1 automated acceptance statement.
