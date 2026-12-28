# Vet med — Current Implementation Roadmap

This roadmap is aligned with [the current project status](PROJECT_STATUS.md). Dependent stages are stacked and must be tested on their exact combined code before merge.

## 0. Existing Local V1 foundation

The current `main` branch contains the established Windows desktop client, local FastAPI service, PostgreSQL 17 persistence, authentication/permissions, clinical records, EGP finance, inventory, encrypted backup creation/verification, audit history and first-run installer tooling.

Inventory package-unit conversions, the login-throttling hardening (PR #16), current request-body upload limits and the anesthesia/visit deletion guard are already in the current code line. Do not re-import older snapshot PRs without a file-level comparison.

## 1. Clinic onboarding, LAN and server migration — PR #18

- First-administrator setup and manager-provisioned staff accounts.
- Private-LAN clinic discovery and authenticated client joining.
- Runtime desktop API selection and clinic CA/TLS trust.
- Safe migration staging: source freeze, encrypted snapshot, verified transfer, offline target restore and old-host demotion.
- Preserve the old database for rollback; never run two writable clinic hosts after cutover.

**Merge gate:** latest CI and security scan on the edited head, discovery restricted to concrete private interfaces, Windows first-run checks, and end-to-end migration/recovery validation. Previous successful runs belong to older commits.

## 2. Invoice stock returns and safe voids — PR #19

- Append-only invoice-linked return and return-line records.
- Cap cumulative returns at the sold invoice-line quantity and original FEFO batch.
- Quarantine/discard expired or undated medication/vaccine returns.
- Do not infer a payment refund from a physical stock return.
- Restrict voids to unpaid invoices with no payment/refund history and account for all linked stock.
- Idempotency, row locking, atomic stock changes and audit events.

**Merge gate:** rebuild on the accepted PR #18 head, run the full PostgreSQL 17/SQLite/Windows suite, and inspect return/void concurrency and rollback.

## 3. Reversible owner/pet duplicate reconciliation — PR #20

- Manual candidate review and preview; never merge automatically.
- Owner matching uses normalized phone/email; names alone are not sufficient.
- Pet matching uses normalized microchip or matching identity fields under the same owner.
- Preserve historical invoice ownership and original medical history.
- Record each moved reference; reversal must stop rather than overwrite later changes.
- Permission gates, idempotency and append-only audit/merge history.

**Merge gate:** rebase on accepted PR #19 and rerun the full suite, including linked visits, vaccinations, follow-ups, hospitalization, attachments and reversal conflicts.

## 4. Consent and emergency workflows

- Versioned clinic-approved consent templates.
- Record signer, responsible staff member, time, action and document version.
- Preserve amendment and withdrawal history.
- Emergency contacts, call attempts and escalation history.
- Separate permissions and audit events. Never assume consent was given.

## 5. Clinic documents and PDF

- Clinic-branded A4 invoices, receipts and medical reports.
- Print preview and reliable page breaks for long records.
- PDF export and multi-page layouts.
- Arabic glyphs, RTL alignment, numbers and totals; English/LTR layout.
- Rendering tests and real printer validation before production distribution.

## 6. Operations, backup and user experience

- Clear server/API/PostgreSQL and connection status.
- Safe connection/host configuration and TLS/firewall diagnostics.
- Backup/restore operator workflow with visible last-successful backup and logs.
- Clear error and recovery instructions; destructive restore remains an offline operation.
- Consistent Arabic/English screens, RTL/LTR, keyboard navigation, accessible contrast and responsive layouts.

## 7. V1 release closeout

- Final independent review of authentication, permissions, audit integrity, uploads, network exposure, migrations and filesystem ACLs.
- Fresh install, upgrade, rollback, service restart and failure-recovery tests on clean Windows environments.
- PostgreSQL 17 migrations, concurrency and encrypted restore to an isolated database.
- Two-client LAN checks using separate Windows environments.
- One immutable release candidate SHA, verified installer checksum, manifest and changelog.
- Authenticode signing and publisher verification before production distribution.

A workflow result for a different SHA or branch base does not satisfy a release gate.

## V2 — Separate scope

Cloud backup, Cloudflare R2, Supabase-backed services, Local/Cloud synchronization/conflict resolution and Android are V2. They are not prerequisites for Local Windows V1.

## Explicitly out of scope

Species-specific clinical decision support, drug/reference ranges and automated medical recommendations are not part of the agreed project scope.
