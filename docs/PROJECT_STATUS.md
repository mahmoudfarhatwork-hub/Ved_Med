# Vet_Med — Current Project Status

**Snapshot:** 28 December 2026  
**Canonical repository:** [mahmoudfarhatwork-hub/Ved_Med](https://github.com/mahmoudfarhatwork-hub/Ved_Med)  
**Source version:** `0.4.21` candidate; not a final release.

> This file is the current status source of truth. Older baseline and audit documents are historical evidence; they must not override this snapshot.

## Release state

- The canonical repository currently has **no published GitHub Release** and no production tag.
- The canonical repository has 17 draft/test-build releases. Do not treat them as production releases or promote their installers.
- `v0.4.20` is the latest historical published release in the source repository; its tags and binary assets have not been migrated to this canonical repository.
- `0.4.21` remains a candidate, not a released installer. Old artifact/checksum entries are historical evidence only; do not assume the artifact remains downloadable.
- The candidate installer is not Authenticode-signed. SHA-256 verifies file integrity, not publisher identity.

See [the release migration manifest](../RELEASE_MANIFEST.md) for source tag and asset fingerprints.

## Main-branch changes already merged

- **PR #13** — historical release/tag migration manifest. Merged on 28 December 2026; it records provenance only and does not create tags, releases or transfer EXE assets.
- **PR #16** — login-throttling hardening. Merged on 24 December 2026, including deterministic PostgreSQL advisory locks, bounded retention/pruning and Alembic revision `0017_login_throttle_indexes`.
- Current main contains bounded upload request-body middleware, backup/restore safeguards, inventory package-unit conversions and anesthesia/visit deletion protection. Do not re-import older snapshots without a file-level comparison.

## Current stacked feature PRs

All three feature branches now form a continuous stack, with latest parent commits preserved using two-parent merge commits. No force push was used.

| PR | Branch → base | Current head | Latest run | Status |
|---|---|---|---|---|
| [#18 — clinic onboarding, LAN discovery and server migration](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/18) | `feat/tokenless-first-admin-staff-profiles` → `main` | `d44f1c0ed74517e0b1dd1d581da78b5a46f2155e` | [#52357569889](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357569889) | Draft; **16/16 jobs passed**, including Windows clean first-run. |
| [#19 — invoice stock returns and safe voids](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/19) | `feat/invoice-stock-returns` → #18 | `1dcde32c5995db2edda4d72cd4aef32966cce7e1` | [#52357647107](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52357647107) | Draft; **16/16 jobs passed**, including Windows clean first-run. |
| [#20 — reversible owner/pet duplicate reconciliation](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/20) | `feat/owner-pet-reconciliation` → #19 | `44577be9e468198256a5ae6fe54856f66db9570b` | [#52360940492](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52360940492) | Draft; pagination/truncation fix and 3,002-record regression test added; exact-head CI is running. Previous head #383f374 passed 16/16. |

### Exact-head validation

- Python 3.12 and 3.14 backend regression/migration suites.
- Python branch coverage (configured floor: 75%).
- PostgreSQL 17 migrations, immutable ledgers and runtime-role isolation.
- PostgreSQL 17 inventory/finance concurrency.
- Encrypted PostgreSQL backup and restore.
- API readiness soak.
- CodeQL; the earlier wildcard-bind alert is resolved/outdated after interface-specific discovery binding.
- Full-history secret scanning.
- Python, npm and Rust dependency audits.
- Frontend typecheck/build; Windows baseline, PowerShell validation, FlaUI test-project build and npm lockfile checks.
- On #18 and #19, Windows NSIS build, install/launch/uninstall smoke test and clean first-run provisioning all passed. PR #20's previous head also passed 16/16 including Windows; the current pagination-fix head is being retested in run #52360940492.

The earlier #18 failures #52355046453 and #52355953418 were on superseded SHAs and exposed two test-fixture issues (invalid UDP port 0 and closing transports after the event loop closed); both were corrected before #18's successful exact-head run. A later manual review found silent candidate truncation in #20; the current fix removes the 3,000-record and first-20 cutoffs, adds offset pagination, and tests a 3,002-owner duplicate group.

### Branch topology and decisions

- #19 is clean and ahead of #18; it no longer has the old 4-commit divergence.
- #20 is clean and ahead of #19; it is correctly stacked on the invoice-return branch.
- PR bodies were refreshed to describe the real bases, exact heads, current runs and remaining acceptance gates.
- All three remain Draft. No feature PR has been merged to main in this pass.

## Other open Draft PRs

| PR | Decision |
|---|---|
| #9 and #10 | Historical documentation snapshots; superseded by this status file. |
| #11 | Old hardening snapshot introduces `0016_staff_user_roles`, conflicting with canonical Alembic history (`0016_login_attempt_ip_index`, `0017_login_throttle_indexes`, then `0018_user_profile_details`). Do not merge unchanged. |
| #12 | Old security/backup snapshot is superseded in relevant areas by newer main-branch code; merging it as a tree snapshot risks regression. |
| #14 | Old upload/login hardening overlaps main and merged PR #16; its alternate `0016_login_attempt_indexes` conflicts with canonical migration history. Port only a demonstrably missing isolated improvement. |

## Integration and V1 software-acceptance gates

**Feature integration into `main`**
- #18 and #19 have passed 16/16 exact-head CI jobs, including Windows clean first-run.
- #20's current pagination/truncation fix is under exact-head CI in run [#52360940492](https://github.com/mahmoudfarhatwork-hub/Ved_Med/actions/runs/52360940492).
- Merge only after the latest exact-head workflow passes, the dependency stack is clean, and there are no unresolved critical/high security findings. Because the PRs are stacked by base branch, merge in reverse dependency order: #20 into #19, then #19 into #18, then #18 into `main`.
- Merging feature code into `main` does **not** mean Local V1 is software-accepted or ready for deployment.

**Required before declaring Local V1 software-accepted**
- Complete Sections 1–7 of [the Software Acceptance Checklist](maintenance/VET_MED_SOFTWARE_ACCEPTANCE_CHECKLIST.md).
- Most importantly, Section 5 requires **two disposable Windows VMs or test PCs on an isolated private LAN**: one test server and one client; verify onboarding/join, HTTPS trust, separate roles, synthetic CRUD, simultaneous inventory/financial updates, disconnect/reconnect and server restart.
- Verify encrypted PostgreSQL backup restoration to a separate disposable VM/database, integrity checks and failed-restore rollback.
- Complete clean Windows install/first-run, restart, upgrade/repair and uninstall checks; review UI/localization/accessibility and security scans.
- Use synthetic owners, animals and financial data only.

**Optional real-clinic rollout checks**
- A real clinic pilot, clinic-owner approval, real patient data, clinic printers/peripherals and live clinical sign-off are **not required to complete the software project**. They should be completed under the clinic's own operational approval before deploying to a live clinic.
- Do not use real clinic data in the isolated software QA environment.

A GitHub Actions Windows runner validates one Windows machine; it does not replace the required two-client isolated-LAN test. No user-connected remote Windows desktop was available during this review.

## Remaining V1 roadmap

1. Finish PR #18 clinic onboarding, LAN discovery and server migration acceptance.
2. Complete PR #19 invoice-linked stock returns and safe voids.
3. Complete PR #20 reversible owner/pet duplicate reconciliation.
4. Consent and emergency workflows: versioned forms, signer/time/action audit, withdrawal history, contacts and escalation.
5. Clinic-branded A4 invoices/receipts/reports, print preview, PDF and Arabic RTL layout.
6. Server/connection status, backup/restore operator UX, Arabic/English localization, keyboard accessibility and consistent screens.
7. Final security, migrations, recovery, Windows lifecycle and release validation.

Species-specific clinical decision support/reference content is **outside the agreed scope**.

## V2 boundary

Cloud backup, R2/Supabase integration, Local/Cloud synchronization and Android are separate V2 work. They are not prerequisites for Local Windows V1.
