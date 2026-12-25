from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from sqlalchemy.engine import make_url

from .backup_tool import MAX_ARCHIVE_BYTES, decrypt_backup

CHUNK_BYTES = 1024 * 1024
_PENDING_NAME = "pending-server-transfer.vmbak"
_claim_lock = threading.Lock()


class ServerMigrationError(ValueError):
    """A safe, user-displayable server migration validation failure."""


class ServerMigrationConflict(ServerMigrationError):
    """A transfer is already staged or the receiver has already been used."""


@dataclass(frozen=True)
class MigrationReceipt:
    filename: str
    size_bytes: int
    sha256: str
    created_at: str
    file_count: int
    database_engine: str


def claim_receiver_token(token_path: Path, supplied_token: str) -> Path:
    """Atomically reserve the one-time receiver token against concurrent uploads."""
    if not isinstance(supplied_token, str) or len(supplied_token) < 32:
        raise ServerMigrationError("Migration receiver token is invalid.")
    claimed = token_path.with_name(token_path.name + ".processing")
    with _claim_lock:
        if claimed.exists():
            raise ServerMigrationConflict("A server migration upload is already being processed.")
        try:
            os.replace(token_path, claimed)
        except FileNotFoundError as exc:
            raise ServerMigrationConflict("This server is not accepting a migration package.") from exc
    try:
        expected = claimed.read_text(encoding="ascii").strip()
    except Exception:
        claimed.unlink(missing_ok=True)
        raise ServerMigrationError("Migration receiver configuration is invalid.")
    if not expected or not hmac.compare_digest(expected, supplied_token):
        try:
            os.replace(claimed, token_path)
        except OSError:
            pass
        raise ServerMigrationError("Migration receiver token was rejected.")
    return claimed


def release_receiver_token_claim(claimed_path: Path, *, consume: bool) -> None:
    """Consume a successful one-time token or restore it after a failed attempt."""
    if consume:
        claimed_path.unlink(missing_ok=True)
        return
    token_path = claimed_path.with_name(claimed_path.name.removesuffix(".processing"))
    if claimed_path.exists() and not token_path.exists():
        os.replace(claimed_path, token_path)
    else:
        claimed_path.unlink(missing_ok=True)


def stage_verified_migration_backup(
    source: BinaryIO,
    *,
    expected_sha256: str,
    passphrase: str,
    database_url: str,
    data_dir: Path,
    allow_sqlite: bool = False,
    max_bytes: int = MAX_ARCHIVE_BYTES,
) -> MigrationReceipt:
    """Stream, hash, decrypt and fully verify a transfer before publishing it as pending."""
    expected_digest = str(expected_sha256 or "").strip().lower()
    if len(expected_digest) != 64 or any(char not in "0123456789abcdef" for char in expected_digest):
        raise ServerMigrationError("A valid SHA-256 digest is required.")
    if len(passphrase) < 16 or len(passphrase) > 256 or not passphrase.strip():
        raise ServerMigrationError("Migration passphrase must contain 16 to 256 non-blank characters.")
    try:
        target_engine = make_url(database_url).get_backend_name()
    except Exception as exc:
        raise ServerMigrationError("The target database configuration is invalid.") from exc
    if target_engine != "postgresql" and not (allow_sqlite and target_engine == "sqlite"):
        raise ServerMigrationError("Server migration requires a PostgreSQL target database.")

    migration_dir = data_dir / "server-migration"
    migration_dir.mkdir(parents=True, exist_ok=True)
    if migration_dir.is_symlink():
        raise ServerMigrationError("Migration staging directory cannot be a symbolic link.")
    pending = migration_dir / _PENDING_NAME
    if pending.exists():
        raise ServerMigrationConflict("A verified migration package is already waiting to be applied.")

    temporary_path: Path | None = None
    digest = hashlib.sha256()
    total = 0
    try:
        with tempfile.NamedTemporaryFile(
            prefix=".server-transfer-", suffix=".upload.tmp",
            dir=migration_dir, delete=False,
        ) as staged:
            temporary_path = Path(staged.name)
            if hasattr(source, "seek"):
                source.seek(0)
            while True:
                chunk = source.read(CHUNK_BYTES)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise ServerMigrationError("Migration package exceeds the maximum supported size.")
                digest.update(chunk)
                staged.write(chunk)
            staged.flush()
            os.fsync(staged.fileno())

        if total < 1:
            raise ServerMigrationError("Migration package is empty.")
        if not hmac.compare_digest(digest.hexdigest(), expected_digest):
            raise ServerMigrationError("Migration package SHA-256 does not match the sender's value.")

        with tempfile.TemporaryDirectory(prefix="server-transfer-verify-", dir=data_dir) as verify_dir:
            manifest = decrypt_backup(temporary_path, passphrase, Path(verify_dir))
            payload = Path(verify_dir) / "payload"
            info_path = payload / "backup-info.json"
            if not info_path.is_file():
                raise ServerMigrationError("Migration package is missing database metadata.")
            info = json.loads(info_path.read_text(encoding="utf-8"))
            database_engine = info.get("database_engine")
            expected_engine = "postgresql" if target_engine == "postgresql" else "sqlite-development-only"
            if database_engine != expected_engine:
                raise ServerMigrationError("Migration package database type does not match the target server.")
            database_file = info.get("database_file")
            expected_database_file = "database.dump" if target_engine == "postgresql" else "database.sqlite"
            if database_file != expected_database_file or not (payload / expected_database_file).is_file():
                raise ServerMigrationError("Migration package database file is missing or has an invalid path.")

        os.replace(temporary_path, pending)
        temporary_path = None
        return MigrationReceipt(
            filename=pending.name,
            size_bytes=total,
            sha256=digest.hexdigest(),
            created_at=str(manifest.get("created_at") or ""),
            file_count=len(manifest.get("files", [])),
            database_engine=database_engine,
        )
    except ServerMigrationError:
        raise
    except Exception as exc:
        raise ServerMigrationError("Migration package could not be decrypted or verified.") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def pending_migration_path(data_dir: Path) -> Path:
    return data_dir / "server-migration" / _PENDING_NAME
