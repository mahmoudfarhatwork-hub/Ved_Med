# Vet_Med — Current Project Status

**Snapshot:** 28 December 2026  
**Canonical repository:** [mahmoudfarhatwork-hub/Ved_Med](https://github.com/mahmoudfarhatwork-hub/Ved_Med)  
**Current main:** `2ac5cdbbcf32801dea432b46a949097ff184010d`  
**Main tree:** `8bf16b23d4af9e3fc5e095785c612dd179960c71`  
**Source version:** `0.4.21` candidate; not a final release.

> This file is the current status source of truth. Older baseline and audit documents are historical evidence; they must not override this snapshot.

## Release state

- The canonical repository currently has **no published GitHub Release** and no production tag.
- The canonical repository has 17 draft/test-build releases. Do not treat them as production releases or promote their installers.
- `v0.4.20` is the latest historical published release in the source repository; its tags and binary assets have not been migrated to this canonical repository.
- `0.4.21` remains a candidate, not a released installer. The candidate artifact/checksum in older documents are historical and its retention window may have expired.
- The candidate installer is not Authenticode-signed. SHA-256 verifies file integrity, not publisher identity.

See [the release migration manifest](RELEASE_TAG_MIGRATION_MANIFEST.md) for the source tag and asset fingerprints.

## Main-branch changes already merged

- **PR #13** — historical release/tag migration manifest. Merged on 28 December 2026; this records provenance only and does not create tags, releases or transfer EXE assets.
- **PR #16** — login-throttling hardening. Merged on 24 December 2026, including deterministic PostgreSQL advisory locks, bounded retention/pruning, no failed-attempt row growth for successful or already-blocked requests, and Alembic revision `0017_login_throttle_indexes`.
- The current main line already contains bounded upload request-body middleware, the current backup/restore safeguards, inventory package-unit conversions and the anesthesia/visit deletion protection. These must not be re-imported from older snapshot branches without a file-level comparison.

## Current feature PR pipeline

The three feature PRs are **stacked** and must be validated in dependency order. Their older successful CI runs do not validate the latest rebased/edited heads.

| PR | Current branch/base | Current state | Evidence and remaining work |
|---|---|---|---|
| [#18 — clinic onboarding, LAN discovery and server migration](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/18) | `feat/tokenless-first-admin-staff-profiles` → `main` | Draft; not merged | Latest edited head: `c1fdb6f384a1220d24be2da8acb2250a0bf4a50a`. New fix binds UDP discovery sockets to concrete private IPv4 interfaces rather than `0.0.0.0`, and keeps API startup resilient if an interface cannot bind. Added regression tests. Latest run #52355046453 was pending at this snapshot; the earlier 16/16 run #52249847343 applies to the previous head only. |
| [#19 — invoice stock returns and safe voids](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/19) | `feat/invoice-stock-returns` → `feat/tokenless-first-admin-staff-profiles` | Draft; not merged | Head: `d314eef6b6ff3fd9aa1f58a3334f5e28fab81c36`. The branch diverges from its new base: it is 24 commits ahead and 4 behind the merge base; GitHub reports it as not mergeable/dirty. Previous 16/16 run #52250156640 predates this stacking change and is not current acceptance. It must be rebased/reconstructed on the latest #18 head and retested. |
| [#20 — reversible owner/pet duplicate reconciliation](https://github.com/mahmoudfarhatwork-hub/Ved_Med/pull/20) | `feat/owner-pet-reconciliation` → `feat/invoice-stock-returns` | Draft; not merged | Head: `33054ead154d432b503bc05c99c2b9e3d56b06ed`. It is correctly stacked on #19 (23 commits ahead, 0 behind), but its previous 16/16 run #52253461491 was against the old base. Re-run after #19 is rebuilt. |

### Merge policy

1. Finish #18's security scan and full CI on the latest head. Review all unresolved CodeQL threads, not merely the overall job conclusion.
2. Rebase/reconstruct #19 on the accepted #18 head. Preserve its invoice-return migration and tests, then rerun the complete workflow.
3. Rebase #20 on the accepted #19 head and rerun the complete workflow.
4. Only then merge #18 → #19 → #20, checking the new main head and rerunning required validation after each merge.

Do not force-merge the dirty #19 branch. A passing historical run, a green check on an old SHA, or a mergeable flag alone is not sufficient.

## Other open Draft PRs

| PR | Review decision |
|---|---|
| #9 — status/roadmap documentation refresh | Older 16 December snapshot; superseded by this status document. Do not merge its stale status claims. |
| #10 — V1 validation baseline document | Documentation-only historical evidence. It may be retained as history, but it is not the current status record. |
| #11 — production-hardening snapshot | Do not merge unchanged. It introduces `0016_staff_user_roles`, which conflicts with the current canonical migration sequence (`0016_login_attempt_ip_index`, `0017_login_throttle_indexes`, then `0018_user_profile_details`). Port only individually reviewed changes, if still needed. |
| #12 — security/backup snapshot | Do not merge as a snapshot. Its backup connection and visit/anesthesia protections are superseded by newer implementations already on main; its old tree would regress unrelated code. |
| #14 — upload limits/login retention | Do not merge unchanged. Login-throttle work is superseded by merged PR #16; request-body limits are already present on main. Its alternate `0016_login_attempt_indexes` conflicts with the canonical `0016` migration. Any unique hardening should be ported as a separate targeted change. |

## V1 completion gates

**Automated code validation**
- Latest CI must pass on the exact final SHA for each merged stage.
- PostgreSQL 17 migration/immutability, concurrency, encrypted backup/restore and Windows installer/first-run checks must be rerun after branch reconstruction.
- Security scanning must be clean or have explicitly reviewed, justified findings. Sonar/CodeQL comments and workflow conclusions must be inspected separately.

**Real-environment validation not yet evidenced**
- Two separate Windows machines on a private LAN, including discovery/join and server migration/cutover.
- Power-loss/reboot recovery and restore from external USB media to an isolated target.
- Windows UI/installer inspection, print/PDF output and hardware/peripheral checks.
- A remote Windows test device was not connected during this review. No claim of GUI-level or two-PC testing is made.

**Release**
- Run the full release workflow on the final main SHA.
- Verify clean install, upgrade, rollback, backup/restore and data-preservation behavior.
- Produce a release manifest, installer SHA-256 and signed Authenticode installer. Do not publish the unsigned candidate as a production installer.

## Remaining V1 roadmap

1. **Clinic setup/LAN/migration:** finish PR #18 review, tests and acceptance.
2. **Invoice stock returns/voids:** finish PR #19 after #18.
3. **Owner/pet reconciliation:** finish PR #20 after #19.
4. **Consent and emergency workflows:** versioned consent forms, signer/time/action audit, withdrawal history, emergency contacts and escalation log.
5. **Documents:** clinic-branded A4 invoices/receipts/reports, preview, PDF export, multi-page layout and Arabic RTL validation.
6. **Operations and UX:** server/connection status, backup/restore operator workflow, Arabic/English RTL/LTR, keyboard accessibility and consistent responsive screens.
7. **V1 closeout:** final security review, migrations, failure recovery, clean Windows lifecycle tests, final release artifact and checksums.

Species-specific clinical decision support/reference content is **outside the agreed scope** and is not part of this roadmap.

## V2 boundary

Cloud backup, R2/Supabase integration, bidirectional Local/Cloud synchronization and Android are separate V2 work. They are not prerequisites for Local Windows V1.
