from __future__ import annotations

import base64
from types import SimpleNamespace

from sqlalchemy import delete

from app import server_migration_api as migration_api
from app.models import AuthSession, User, UserPermission

_PASS_B64 = base64.b64encode(b\"MigrationPassphrase-2026\").decode(\"ascii\")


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
        "x-vetmed-backup-passphrase": "MigrationPassphrase-2026",
    })
    assert response.status_code == 201, response.text
    assert response.json()["status"] == "verified_pending_offline_restore"
    assert response.json()["restore_required"] is True
    assert calls == [b"encrypted-transfer"]
    assert not token_file.exists()


def test_migration_receiver_restores_token_after_rejected_authorization(client, monkeypatch, tmp_path):
    _clear_target_users(client)
    token_file = tmp_path / "receiver.token"
    token_file.write_text("D" * 64, encoding="ascii")
    monkeypatch.setattr(migration_api, "APP_ENV", "production")
    monkeypatch.setattr(migration_api, "TOKEN_FILE", token_file)

    response = _https_post(client, {
        "x-vetmed-migration-token": "E" * 64,
        "x-vetmed-migration-sha256": "0" * 64,
        "x-vetmed-backup-passphrase": "MigrationPassphrase-2026",
    })
    assert response.status_code == 401
    assert token_file.read_text(encoding="ascii") == "D" * 64
