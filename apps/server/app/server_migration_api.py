from __future__ import annotations

import os
import base64
import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select

from .backup_tool import MAX_ARCHIVE_BYTES
from .config import APP_ENV, DATABASE_URL, DATA_DIR
from .models import User
from .server_migration import (
    ServerMigrationConflict,
    ServerMigrationError,
    claim_receiver_token,
    release_receiver_token_claim,
    stage_verified_migration_backup,
)

router = APIRouter()
TOKEN_FILE = DATA_DIR / "server-migration-receiver.token"
MIGRATION_DIRECTORY = DATA_DIR / "server-migration"
CHUNK_BYTES = 1024 * 1024


@router.post("/api/server-migration/receive", status_code=201)
async def receive_server_migration(request: Request):
    """Receive one encrypted clinic snapshot on a fresh target host; never restore online."""
    if APP_ENV != "production":
        raise HTTPException(404, "Server migration receiver is available only on a production clinic host.")
    if request.url.scheme.lower() != "https":
        raise HTTPException(426, "Server migration is accepted only over HTTPS.")

    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/octet-stream":
        raise HTTPException(415, "Migration transfer must use application/octet-stream.")

    supplied_token = request.headers.get("x-vetmed-migration-token", "")
    expected_sha256 = request.headers.get("x-vetmed-migration-sha256", "")
    passphrase_encoded = request.headers.get("x-vetmed-backup-passphrase-b64", "")
    if not supplied_token or not expected_sha256 or not passphrase_encoded:
        raise HTTPException(401, "Migration authorization and integrity headers are required.")
    try:
        passphrase = base64.b64decode(passphrase_encoded, validate=True).decode("utf-8")
    except Exception as exc:
        raise HTTPException(422, "Migration passphrase header is invalid.") from exc
    if len(passphrase) < 16 or len(passphrase) > 256 or not passphrase.strip():
        raise HTTPException(422, "Migration passphrase must contain 16 to 256 non-blank characters.")

    content_length = request.headers.get("content-length")
    if content_length:
        try:
            declared = int(content_length)
        except ValueError as exc:
            raise HTTPException(400, "Invalid Content-Length.") from exc
        if declared < 1 or declared > MAX_ARCHIVE_BYTES:
            raise HTTPException(413, "Migration package exceeds the maximum supported size.")

    factory = getattr(request.app.state, "test_session_factory", None)
    if factory is None:
        from .database import SessionLocal
        factory = SessionLocal
    with factory() as db:
        if db.scalar(select(User.id).limit(1)) is not None:
            raise HTTPException(409, "Target clinic already has user accounts. Refusing to overwrite an initialized clinic.")

    if TOKEN_FILE.is_symlink() or not TOKEN_FILE.is_file():
        raise HTTPException(409, "This target is not prepared to receive a server migration.")
    try:
        claimed_token = claim_receiver_token(TOKEN_FILE, supplied_token)
    except ServerMigrationConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except ServerMigrationError as exc:
        raise HTTPException(401, str(exc)) from exc

    temporary_path: Path | None = None
    consumed = False
    try:
        MIGRATION_DIRECTORY.mkdir(parents=True, exist_ok=True)
        if MIGRATION_DIRECTORY.is_symlink():
            raise HTTPException(409, "Migration staging directory is unsafe.")
        with tempfile.NamedTemporaryFile(
            prefix=".server-transfer-", suffix=".receive.tmp",
            dir=MIGRATION_DIRECTORY, delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            received = 0
            async for chunk in request.stream():
                if not chunk:
                    continue
                received += len(chunk)
                if received > MAX_ARCHIVE_BYTES:
                    raise HTTPException(413, "Migration package exceeds the maximum supported size.")
                stream.write(chunk)
            stream.flush()
            os.fsync(stream.fileno())

        with temporary_path.open("rb") as staged:
            receipt = stage_verified_migration_backup(
                staged,
                expected_sha256=expected_sha256,
                passphrase=passphrase,
                database_url=DATABASE_URL,
                data_dir=DATA_DIR,
                max_bytes=MAX_ARCHIVE_BYTES,
            )
        consumed = True
        return {
            "accepted": True,
            "status": "verified_pending_offline_restore",
            "filename": receipt.filename,
            "size_bytes": receipt.size_bytes,
            "sha256": receipt.sha256,
            "created_at": receipt.created_at,
            "file_count": receipt.file_count,
            "database_engine": receipt.database_engine,
            "restore_required": True,
            "api_was_not_replaced": True,
        }
    except ServerMigrationConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except ServerMigrationError as exc:
        raise HTTPException(422, str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(503, "Migration transfer could not be staged. The target database was not restored.") from exc
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        release_receiver_token_claim(claimed_token, consume=consumed)
