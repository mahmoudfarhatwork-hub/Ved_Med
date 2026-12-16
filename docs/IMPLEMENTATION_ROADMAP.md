# Vet med — Implementation Roadmap (status 16 December 2026)

This roadmap reflects the current repository and the primary source PR state. The order is dependency-driven. Do not merge an old feature branch wholesale into the current source.

## Track 0 — Establish one source and release candidate

**Status: partially established.**
- Primary source of truth is veterinarydev-png/Ved_Med:main.
- Current secondary mirror head reviewed here: 8c510d29026649b600f1e8b0235ffc21563dfb6d.
- Official Windows release is v0.4.20; 0.4.21 remains source candidate.
- PR #39 records Local V1 provenance, but the test run was on a different test-mirror SHA. Compare all release-relevant files before claiming exact full-tree equivalence.
- No new release tag until current exact SHA has complete test evidence and acceptance.

## Track 1 — Local V1 production acceptance

**Code foundation: present. Production acceptance: incomplete.**

1. Freeze one exact source SHA and create a clean Windows 10/11 test environment.
2. Install NSIS package and execute first-run PostgreSQL 17 + API provisioning.
3. Create initial manager only in disposable test data; test employee join package and CA trust.
4. Verify service and API restart after service restart and full Windows OS reboot.
5. Run server + at least two physical Windows clients on a real Private LAN; test network loss/recovery, IP change and concurrency.
6. Create encrypted backup to separate media; restore to isolated Staging and validate DB, attachments, audit chain, inventory and finance balances.
7. Complete role/permission review, upgrade/uninstall retention, Authenticode signing, printer/PDF review and clinic-owner acceptance.

## Track 2 — Cloud foundation and live acceptance

**Code foundation: partial on old branches and Primary PR #29. Live service: not accepted.**

1. Review/move only needed Cloud code onto the latest primary source; do not use old MTF PR #3/#4 as direct merge branches.
2. Provision approved hosting and Supabase project with server-side secrets only.
3. Deploy Cloud API over HTTPS; run migrations and validate login, bootstrap, permissions and core CRUD from Desktop.
4. Exercise private attachment upload/download/delete and encrypted database + Storage archive/restore end-to-end.
5. Provision R2 only after owner approval; migrate archives, download them again, compare SHA-256, and perform a real restore drill.
6. Document cost, retention, RPO/RTO, monitoring, backup lifecycle and failback.

## Track 3 — Complete Hybrid synchronization

**Current state: foundation/transport staging only; not production-ready.**

1. Design immutable event envelopes, stable UUID mapping and parent/child dependency ordering.
2. Implement transactional Inbox apply with idempotency, validation and safe retries.
3. Implement tombstones/deletions and replay handling without ledger corruption.
4. Add attachment transfer, checksums, interrupted-transfer resume and retry/backoff.
5. Build manager conflict review/resolution with auditable choices and human approval.
6. Test two-way Local↔Cloud sync on disposable datasets under disconnect/restart/concurrent edits.
7. Implement snapshot, reconciliation, single-writer cutover, rollback and split-brain prevention.

Do not enable Hybrid transport for real clinic records before every item is accepted.

## Track 4 — Vet_Med V2: Android remote manager

**Status: planned, not implemented as an Android application.**

The current README defines V2 as an Android remote-management app / manager dashboard over Cloud. There is no delivered Android app or established V2 acceptance package in the inspected source tree.

Required planning before implementation:
- Define target users, manager tasks, read-only vs write capabilities and permissions.
- Define Android screens, navigation, RTL/Arabic, authentication, session revocation and device trust.
- Define Cloud API contract and access audit; never put Supabase service-role or storage secrets in the app.
- Decide push notifications, offline/cache behavior, device loss and remote session revocation.
- Define release channels, signing, privacy policy and acceptance tests.
- Build the Android client only after Cloud API security and data access are accepted.

No meaningful overall V2 percentage is assigned until this scope is approved; the Android app itself is currently unimplemented.

## Track 5 — Remaining clinical/product completeness

- Duplicate owner/pet detection and supervised merge preserving history.
- Clinic-approved consent and emergency workflows.
- Species-specific clinical decision support with references reviewed by a veterinarian.
- Branded Arabic A4 reports, invoices/receipts and printer acceptance.
- Complete English/LTR localization after stable translation keys.
- Document operational retention, recovery, privacy and support procedures.

## Production acceptance is separate from feature completion

Production remains blocked until exact-head CI, Windows first-run/reboot, physical LAN, backup restore, security, role testing and written clinic-owner acceptance all pass. Cloud/Hybrid/V2 have separate live-service acceptance gates.