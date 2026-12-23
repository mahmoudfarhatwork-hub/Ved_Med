# Vet_Med — Software Build & Acceptance Status

**Snapshot:** 24 December 2026  
**Canonical repository:** `mahmoudfarhatwork-hub/Ved_Med`  
**Main commit:** `8c906dfe0716057df7e554848f886c13f41937e3`  
**Main tree:** `426d7938aa723bbc8e82ecc75ab1951c87a54cc9`  
**Best verified V1 source tree:** matches canonical `main`  
**Source automated acceptance:** PASS (11/11 jobs)  
**Canonical-repository CI rerun:** BLOCKED before runner allocation  
**Clinic-specific field acceptance:** OUT OF SCOPE — not a completion gate  
**Decision:** Strong V1 software candidate. Final software release readiness remains subject to the open security follow-up, canonical CI, and the software QA gates below.

## 1. Version-selection rule

The selected version is not automatically the branch with the newest commit date. The canonical baseline is the strongest verified combination of:
- complete business functionality and coherent workflows;
- security and data-integrity behavior;
- test coverage and successful reproducible builds;
- Windows installation, startup, upgrade and removal behavior;
- interface completeness, accessibility and maintainability.

Feature branches are not considered superior merely because they are newer or contain more files. A branch must prove that it improves the product without dropping existing functionality or weakening verified behavior.

## 2. Canonical repository and provenance

- Canonical repository: `mahmoudfarhatwork-hub/Ved_Med`.
- PR [#15 — Import verified Vet_Med V1 readiness snapshot](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/15) merged the selected V1 source tree.
- Source: [veterinarydev-png/Ved_Med#40](https://github.com/veterinarydev-png/Ved_Med/pull/40).
- Source commit: `868075cecaeb447def4de03b348002cdfed022f0`.
- Source PR #40 tree and canonical `main` tree were verified identical: `426d7938aa723bbc8e82ecc75ab1951c87a54cc9`.
- Canonical merge commit: `8c906dfe0716057df7e554848f886c13f41937e3`.
- No force-push was used; source repositories and their histories remain intact.

## 3. Automated acceptance evidence

The selected source tree passed:
- [Source Actions run #50796213062](https://github.com/veterinarydev-png/Ved_Med/actions/runs/50796213062): **11/11 jobs succeeded**.
- Backend regression: **239/239 tests** on Python 3.12 and **239/239** on Python 3.14.
- Frontend TypeScript/typecheck/production build and npm dependency audit.
- Python dependency audit.
- PostgreSQL 17 migrations, append-only ledger checks and restricted runtime-role isolation.
- PostgreSQL 17 inventory/finance concurrency.
- PostgreSQL 17 encrypted backup and restore.
- Windows Server 2025 protection against overwriting an unrelated PostgreSQL installation.
- Windows NSIS installer build, install, launch, uninstall and clean first-run provisioning.

The passed run was executed in the source repository. Its source tree matches canonical `main`, but this is not a substitute for a successful workflow run inside the canonical repository.

### Canonical CI status

Canonical PR #15 workflow attempt #51390280746 failed before runner allocation: jobs reported `runner_id=0` and had no executed steps. This is an infrastructure blockage, not a code-test failure. A successful canonical run is still required.

## 4. Security follow-up — not merged

PR [#16 — Serialize login throttling and prevent 429 attempt growth](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/16) remains Draft.

It proposes:
- PostgreSQL transaction advisory locks around account/IP throttle checks;
- no login-attempt rows for successful logins or requests already blocked with HTTP 429;
- bounded cleanup of expired failed-attempt rows;
- supporting indexes and migration `0017_login_attempt_throttle_indexes`.

Do not merge it until its migration chain, concurrency behavior and regression tests pass on the canonical repository. Older PRs #11 and #14 contain competing Alembic revision definitions; they must be reconciled rather than merged as-is.

## 5. Remaining software-release gates

The following are software-quality requirements, not clinic deployment requirements:

1. Run the full workflow successfully from the canonical repository on the exact release candidate.
2. Complete independent review of authentication, permissions, audit integrity, uploads, backup/restore, migrations and error handling.
3. Resolve and test the login-throttling follow-up and any migration conflicts.
4. Add or verify static-analysis/security scanning, dependency review for native components, and a documented coverage threshold.
5. Run longer concurrency/load and restart/recovery tests using synthetic data.
6. Validate installation, first launch, upgrade/repair, uninstall and data-preservation behavior in clean Windows virtual machines.
7. Validate two-client LAN behavior in isolated test machines or VMs, including permission boundaries, concurrent updates, disconnect/reconnect and server restart.
8. Restore encrypted backups in a separate disposable environment and verify the database, attachment files, audit history and integrity checks.
9. Complete Arabic RTL/English LTR, keyboard accessibility, responsive layout, visual consistency and critical user-flow review.
10. Produce a versioned release artifact with checksum, manifest, changelog and verified signing status. A checksum proves integrity, not publisher identity.

Use [VET_MED_SOFTWARE_ACCEPTANCE_CHECKLIST.md](VET_MED_SOFTWARE_ACCEPTANCE_CHECKLIST.md) to record evidence. Use synthetic data only.

## 6. Explicitly excluded

These are **not** required to declare the software build complete:
- a real clinic pilot or parallel clinic deployment;
- clinic-owner, doctor or receptionist sign-off;
- testing on a real clinic's hardware or peripherals;
- real patient data or operational clinical records.

The project can be completed and released as software without claiming that a particular clinic has deployed or approved it. Any later real-world deployment decision is separate from this repository's engineering completion.

## 7. V2 boundary

Cloud/hybrid synchronization, remote management and Android remain separate V2 scope. They are not prerequisites for completing the local Windows V1 software.
