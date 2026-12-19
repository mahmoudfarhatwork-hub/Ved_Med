# V1 Validation Baseline

**Purpose:** record the available source and CI evidence for the Local V1 release decision. This is a provenance record, not a production-readiness certificate.

## Canonical source

- Canonical repository: `mahmoudfarhatwork-hub/Ved_Med`
- Production source branch: `main`
- Canonical source commit: `8c510d29026649b600f1e8b0235ffc21563dfb6d`
- Equivalent snapshot in `veterinarydev-png/Ved_Med`: `1c72be72a49ec9de3204d87f523fb50dbf1ef1e8`
- Both main commits point to the same Git tree: `509b393fc64aa5ff49dbcfb9ee23ed3e2758e62e`.

The two repositories have separate commit histories, so their commit SHAs and ancestry differ even though these main snapshots have the same tree.

## Recorded CI evidence

- Test repository: `inkstick339-spec/Test2_ved_med`
- Tested branch: `main`
- Tested commit: `c66141b30c02b9b22b5ab15d42ab8abf6071167de69ec4c4f5152f45d7840005`
- Workflow run: [49002792852](https://github.com/inkstick339-spec/Test2_ved_med/actions/runs/49002792852)
- Result: **success — 7/7 jobs**
- Backend suite: **223 passed**
- Reported validation areas: desktop frontend typecheck/build, API tests, PostgreSQL 17 migrations and append-only guards, concurrent inventory/finance acceptance, encrypted PostgreSQL backup/restore, protected PostgreSQL installation, Windows NSIS install/launch/uninstall, and clean first-run server provisioning.

The run record is independently visible as completed successfully for the tested Test2 commit. It is evidence for that test-repository commit, not proof that every file in the canonical repository was tested byte-for-byte.

## Cross-repository source comparison

The existing source validation record states that these production-critical files were fetched from both the source repository and Test2 mirror and matched at the time of review:

- `apps/server/app/main.py`
- `apps/server/app/models.py`
- `apps/server/app/database.py`
- `apps/server/app/security.py`
- `apps/server/app/backup_tool.py`
- `apps/desktop/src/App.tsx`
- `apps/desktop/src/api.ts`
- `apps/desktop/package.json`
- `apps/desktop/src-tauri/Cargo.toml`
- `apps/server/requirements.txt`
- `apps/server/migrations/versions/0015_restrict_anesthesia_visit_delete.py`
- `scripts/first-run-local-server.ps1`
- `scripts/install-api-task.ps1`

The canonical and source `main` commits share the same Git tree, so that comparison applies to the same source snapshot. The test mirror also contains GitHub Actions workflow files that are intentionally absent from the canonical production repository; CI-only files must not be copied merely to make repository trees identical.

**Boundary:** the available comparison covers the listed files, not every tracked file byte-for-byte. The successful CI run does not prove a full Windows OS reboot, a physical multi-PC clinic LAN, or acceptance by a real clinic.

## Remaining acceptance gates

Before production use, complete and record:
1. Full Windows reboot and service/API recovery.
2. Server plus at least two Windows client devices on a real clinic LAN.
3. Restore drill from physically separate backup media into staging, with comparison of relationships, attachments, audit events, and balances.
4. Explicit clinic acceptance by the relevant users.

## Release rule

1. Keep canonical `main` as the source of truth.
2. Prepare each fix in a dedicated branch and pull request.
3. Test the exact candidate snapshot and record its commit and workflow URL.
4. Do not tag or publish a production installer until CI and the remaining Windows/LAN/backup acceptance gates are signed off.
