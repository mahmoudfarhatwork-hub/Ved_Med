from __future__ import annotations

import base64
import threading
from types import SimpleNamespace

from sqlalchemy import delete

from app import server_migration_api as migration_api
from app.models import AuthSession, User, UserPermission

_PASS_B64 = base64.b64encode(b"MigrationPassphrase-2026").decode("ascii")


def _clear_target_users(client) -> None:
    factory = client.app.state.test_session_factory
    with factory() as db:
        db.execute(delete(AuthSession))
        db.execute(delete(UserPermission))
        db.execute(delete(User))
        db.commit()


def _https_post(client, headers: dict[str, str], content: bytes = b"encrypted-transfer"):
    return client.post(
        "https://testserver/api/server-migration/receive",
        content=content,
        headers={"content-type": "application/octet-stream", **headers},
    )


def test_migration_receiver_requires_https(client, monkeypatch, tmp_path):
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", tmp_path / "receiver.token")
    response = client.post(
        "/api/server-migration/receive",
        content=b"not-accepted-over-http",
        headers={"content-type": "application/octet-stream"},
    )
    assert response.status_code == 426
    assert "HTTPS" in response.json()["detail"]


def test_migration_receiver_rejects_malformed_headers_before_claiming_token(client, monkeypatch, tmp_path):
    _clear_target_users(client)
    token_file = tmp_path / "receiver.token"
    token_file.write_text("A" * 64, encoding="ascii")
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", token_file)

    malformed_digest = _https_post(client, {
        "x-vetmed-migration-token": "A" * 64,
        "x-vetmed-migration-sha256": "not-a-sha256",
        "x-vetmed-backup-passphrase-b64": _PASS_B64,
    })
    assert malformed_digest.status_code == 422
    assert token_file.read_text(encoding="ascii") == "A" * 64

    malformed_token = _https_post(client, {
        "x-vetmed-migration-token": "not-a-valid-token",
        "x-vetmed-migration-sha256": "0" * 64,
        "x-vetmed-backup-passphrase-b64": _PASS_B64,
    })
    assert malformed_token.status_code == 401
    assert token_file.read_text(encoding="ascii") == "A" * 64

    oversized_passphrase_header = _https_post(client, {
        "x-vetmed-migration-token": "A" * 64,
        "x-vetmed-migration-sha256": "0" * 64,
        "x-vetmed-backup-passphrase-b64": "A" * 1369,
    })
    assert oversized_passphrase_header.status_code == 422
    assert token_file.read_text(encoding="ascii") == "A" * 64


def test_migration_receiver_refuses_initialized_clinic_without_consuming_token(client, monkeypatch, tmp_path):
    token_file = tmp_path / "receiver.token"
    token_file.write_text("A" * 64, encoding="ascii")
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", token_file)

    response = _https_post(client, {
        "x-vetmed-migration-token": "A" * 64,
        "x-vetmed-migration-sha256": "0" * 64,
        "x-vetmed-backup-passphrase-b64": _PASS_B64,
    })
    assert response.status_code == 409
    assert "already has user accounts" in response.json()["detail"]
    assert token_file.read_text(encoding="ascii") == "A" * 64


def test_migration_receiver_consumes_token_only_after_verified_staging(client, monkeypatch, tmp_path):
    _clear_target_users(client)
    token_file = tmp_path / "receiver.token"
    token_file.write_text("B" * 64, encoding="ascii")
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", token_file)
    monkeypatch.setattr(migration_api, "MIGRATION_DIRECTORY", tmp_path / "migration")
    monkeypatch.setattr(migration_api, "DATA_DIR", tmp_path / "target-data")
    monkeypatch.setattr(migration_api, "DATABASE_URL", "postgresql+psycopg://unused:unused@127.0.0.1/vetmed")

    calls = []
    loop_threads = set()
    worker_threads = set()
    offloaded_functions = []
    actual_run_in_threadpool = migration_api.run_in_threadpool

    async def tracked_run_in_threadpool(function, *args, **kwargs):
        loop_threads.add(threading.get_ident())
        offloaded_functions.append(getattr(function, "__name__", type(function).__name__))

        def invoke():
            worker_threads.add(threading.get_ident())
            return function(*args, **kwargs)

        return await actual_run_in_threadpool(invoke)

    monkeypatch.setattr(migration_api, "run_in_threadpool", tracked_run_in_threadpool)

    def fake_stage(stream, **kwargs):
        calls.append(stream.read())
        assert kwargs["passphrase"] == "MigrationPassphrase-2026"
        return SimpleNamespace(
            filename="pending-server-transfer.vmbak",
            size_bytes=len(calls[0]),
            sha256="c" * 64,
            created_at="2026-12-25T00:00:00Z",
            file_count=4,
            database_engine="postgresql",
        )
    monkeypatch.setattr(migration_api, "stage_verified_migration_backup", fake_stage)

    response = _https_post(client, {
        "x-vetmed-migration-token": "B" * 64,
        "x-vetmed-migration-sha256": "c" * 64,
        "x-vetmed-backup-passphrase-b64": _PASS_B64,
    })
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "verified_pending_offline_restore"
    assert response.json()["restore_required"] is True
    assert calls == [b"encrypted-transfer"]
    assert not token_file.exists()
    assert {"_target_clinic_is_initialized", "_write_migration_chunk", "_flush_and_sync_migration_stream", "_stage_migration_backup_file"} <= set(offloaded_functions)
    assert loop_threads
    assert worker_threads
    assert loop_threads.isdisjoint(worker_threads)


def test_migration_receiver_restores_token_after_rejected_authorization(client, monkeypatch, tmp_path):
    _clear_target_users(client)
    token_file = tmp_path / "receiver.token"
    token_file.write_text("D" * 64, encoding="ascii")
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", token_file)

    response = _https_post(client, {
        "x-vetmed-migration-token": "E" * 64,
        "x-vetmed-migration-sha256": "0" * 64,
        "x-vetmed-backup-passphrase-b64": _PASS_B64,
    })
    assert response.status_code == 401
    assert token_file.read_text(encoding="ascii") == "D" * 64


def test_migration_status_is_visible_only_to_primary_admin(client, admin_headers, staff_headers, monkeypatch, tmp_path):
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", tmp_path / "receiver.token")
    monkeypatch.setattr(migration_api, "MIGRATION_DIRECTORY", tmp_path / "server-migration")
    (tmp_path / "receiver.token").write_text("one-time", encoding="ascii")
    (tmp_path / "server-migration").mkdir()
    (tmp_path / "server-migration" / "pending-server-transfer.vmbak").write_bytes(b"verified-placeholder")

    response = client.get("/api/server-migration/status", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["production"] is True
    assert response.json()["receiver_prepared"] is True
    assert response.json()["pending_restore"] is True

    denied = client.get("/api/server-migration/status", headers=staff_headers)
    assert denied.status_code == 403


def test_lan_target_discovery_is_primary_admin_only_and_returns_verified_candidates(client, admin_headers, staff_headers, monkeypatch):
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    expected = [{
        "ip_address": "192.168.1.55",
        "hostname": "vetmed.local",
        "api_port": 8765,
        "ca_sha256": "A" * 64,
        "verification_code": "A" * 16,
    }]
    monkeypatch.setattr(migration_api, "_discover_clinic_peers", lambda: expected)

    response = client.post("/api/server-migration/discover-targets", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["targets"] == expected
    assert response.json()["discovery_port"] == 8766

    denied = client.post("/api/server-migration/discover-targets", headers=staff_headers)
    assert denied.status_code == 403


def test_lan_target_discovery_is_unavailable_in_development(client, admin_headers, monkeypatch):
    monkeypatch.setattr(migration_api, "APP_ENV", "development")
    response = client.post("/api/server-migration/discover-targets", headers=admin_headers)
    assert response.status_code == 409

def test_migration_receiver_restores_token_when_archive_verification_fails(client, monkeypatch, tmp_path):
    _clear_target_users(client)
    token_file = tmp_path / "receiver.token"
    token_file.write_text("F" * 64, encoding="ascii")
    migration_directory = tmp_path / "migration-staging"
    data_directory = tmp_path / "target-data"
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", token_file)
    monkeypatch.setattr(migration_api, "MIGRATION_DIRECTORY", migration_directory)
    monkeypatch.setattr(migration_api, "DATA_DIR", data_directory)
    monkeypatch.setattr(
        migration_api,
        "DATABASE_URL",
        "postgresql+psycopg://unused:unused@127.0.0.1/vetmed",
    )

    def reject_archive_verification(stream, **kwargs):
        assert stream.read() == b"encrypted-transfer"
        raise migration_api.ServerMigrationError("simulated archive verification failure")

    monkeypatch.setattr(
        migration_api,
        "stage_verified_migration_backup",
        reject_archive_verification,
    )

    response = _https_post(client, {
        "x-vetmed-migration-token": "F" * 64,
        "x-vetmed-migration-sha256": "f" * 64,
        "x-vetmed-backup-passphrase-b64": _PASS_B64,
    })

    assert response.status_code == 422
    assert token_file.read_text(encoding="ascii") == "F" * 64
    assert not (data_directory / "server-migration" / "pending-server-transfer.vmbak").exists()
    assert migration_directory.is_dir()
    assert list(migration_directory.iterdir()) == []




def test_discovery_returns_no_candidates_when_no_private_interface_exists(monkeypatch):
    monkeypatch.setattr(migration_api, "_local_ipv4_addresses", lambda: set())
    assert migration_api._discover_clinic_peers() == []
