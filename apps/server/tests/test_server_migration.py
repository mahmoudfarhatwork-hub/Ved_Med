from __future__ import annotations

import hashlib
import io
import sqlite3
from pathlib import Path

import pytest

from app.backup_tool import create_backup
from app.server_migration import (
    ServerMigrationConflict,
    ServerMigrationError,
    claim_receiver_token,
    pending_migration_path,
    release_receiver_token_claim,
    stage_verified_migration_backup,
)


def _seed_database(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS migration_probe (value TEXT NOT NULL)")
        connection.execute("INSERT INTO migration_probe(value) VALUES ('clinic-data')")


def _make_sqlite_backup(tmp_path: Path, passphrase: str = "MigrationPassphrase-2026") -> Path:
    database = tmp_path / "source.sqlite"
    data_dir = tmp_path / "source-data"
    (data_dir / "uploads").mkdir(parents=True)
    (data_dir / "uploads" / "attachment.txt").write_text("patient attachment", encoding="utf-8")
    _seed_database(database)
    return create_backup(
        tmp_path / "backups",
        f"sqlite:///{database.as_posix()}",
        data_dir,
        passphrase,
    )


def test_receiver_token_is_one_time_and_can_be_released_after_failure(tmp_path):
    token_file = tmp_path / "receiver.token"
    token_file.write_text("A" * 64, encoding="ascii")

    claim = claim_receiver_token(token_file, "A" * 64)
    assert not token_file.exists()
    assert claim.is_file()
    release_receiver_token_claim(claim, consume=False)
    assert token_file.read_text(encoding="ascii") == "A" * 64

    claim = claim_receiver_token(token_file, "A" * 64)
    release_receiver_token_claim(claim, consume=True)
    assert not token_file.exists()


def test_receiver_token_rejects_wrong_value_without_consuming_token(tmp_path):
    token_file = tmp_path / "receiver.token"
    token_file.write_text("B" * 64, encoding="ascii")

    with pytest.raises(ServerMigrationError, match="rejected"):
        claim_receiver_token(token_file, "C" * 64)

    assert token_file.read_text(encoding="ascii") == "B" * 64


def test_receiver_token_rejects_concurrent_claim(tmp_path):
    token_file = tmp_path / "receiver.token"
    token_file.write_text("D" * 64, encoding="ascii")
    first_claim = claim_receiver_token(token_file, "D" * 64)

    with pytest.raises(ServerMigrationConflict):
        claim_receiver_token(token_file, "D" * 64)

    release_receiver_token_claim(first_claim, consume=False)


def test_stage_verified_migration_backup_rejects_sqlite_target(tmp_path):
    backup = _make_sqlite_backup(tmp_path)
    digest = hashlib.sha256(backup.read_bytes()).hexdigest()

    with pytest.raises(ServerMigrationError, match="PostgreSQL target"):
        stage_verified_migration_backup(
            io.BytesIO(backup.read_bytes()),
            expected_sha256=digest,
            passphrase="MigrationPassphrase-2026",
            database_url=f"sqlite:///{(tmp_path / 'target.sqlite').as_posix()}",
            data_dir=tmp_path / "target-data",
        )


def test_stage_verified_migration_backup_rejects_bad_digest_without_pending_file(tmp_path):
    backup = _make_sqlite_backup(tmp_path)
    with pytest.raises(ServerMigrationError, match="SHA-256"):
        stage_verified_migration_backup(
            io.BytesIO(backup.read_bytes()),
            expected_sha256="0" * 64,
            passphrase="MigrationPassphrase-2026",
            database_url="sqlite:///unused.db",
            data_dir=tmp_path / "target-data",
            allow_sqlite=True,
        )
    assert not pending_migration_path(tmp_path / "target-data").exists()


def test_stage_verified_migration_backup_rejects_wrong_passphrase(tmp_path, monkeypatch):
    backup = _make_sqlite_backup(tmp_path)

    class Parsed:
        def get_backend_name(self):
            return "sqlite"

    monkeypatch.setattr("app.server_migration.make_url", lambda _url: Parsed())
    with pytest.raises(ServerMigrationError, match="decrypted or verified"):
        stage_verified_migration_backup(
            io.BytesIO(backup.read_bytes()),
            expected_sha256=hashlib.sha256(backup.read_bytes()).hexdigest(),
            passphrase="IncorrectMigrationPassphrase",
            database_url="postgresql+psycopg://vetmed:secret@127.0.0.1/vetmed",
            data_dir=tmp_path / "target-data",
            allow_sqlite=True,
        )
    assert not pending_migration_path(tmp_path / "target-data").exists()


def test_stage_verified_migration_backup_accepts_valid_development_fixture(tmp_path, monkeypatch):
    backup = _make_sqlite_backup(tmp_path)

    class Parsed:
        def get_backend_name(self):
            return "sqlite"

    monkeypatch.setattr("app.server_migration.make_url", lambda _url: Parsed())
    receipt = stage_verified_migration_backup(
        io.BytesIO(backup.read_bytes()),
        expected_sha256=hashlib.sha256(backup.read_bytes()).hexdigest(),
        passphrase="MigrationPassphrase-2026",
        database_url="sqlite:///unused.db",
        data_dir=tmp_path / "target-data",
        allow_sqlite=True,
    )
    pending = pending_migration_path(tmp_path / "target-data")
    assert pending.is_file()
    assert pending.read_bytes() == backup.read_bytes()
    assert receipt.database_engine == "sqlite-development-only"
    assert receipt.sha256 == hashlib.sha256(backup.read_bytes()).hexdigest()


def test_stage_verified_migration_backup_refuses_to_replace_pending_package(tmp_path, monkeypatch):
    backup = _make_sqlite_backup(tmp_path)
    target_data = tmp_path / "target-data"
    pending = pending_migration_path(target_data)
    pending.parent.mkdir(parents=True)
    pending.write_bytes(b"already-staged")

    class Parsed:
        def get_backend_name(self):
            return "sqlite"

    monkeypatch.setattr("app.server_migration.make_url", lambda _url: Parsed())
    with pytest.raises(ServerMigrationConflict, match="already waiting"):
        stage_verified_migration_backup(
            io.BytesIO(backup.read_bytes()),
            expected_sha256=hashlib.sha256(backup.read_bytes()).hexdigest(),
            passphrase="MigrationPassphrase-2026",
            database_url="postgresql+psycopg://vetmed:secret@127.0.0.1/vetmed",
            data_dir=target_data,
        )
    assert pending.read_bytes() == b"already-staged"
