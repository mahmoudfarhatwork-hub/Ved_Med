from __future__ import annotations

import asyncio
import base64
import hashlib
import ipaddress
import json
import os
import secrets
import select as socket_select
import socket
import tempfile
import time
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from .backup_tool import MAX_ARCHIVE_BYTES
from .config import APP_ENV, DATABASE_URL, DATA_DIR
from .models import User
from .security import get_current_user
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

DISCOVERY_PORT = 8766
DISCOVERY_PROTOCOL = "vetmed-clinic-discovery"
DISCOVERY_MAX_RESPONSE_BYTES = 16384
MIGRATION_FILE_WRITE_BUFFER_BYTES = 1024 * 1024


def _require_primary_admin(user: User) -> None:
    if not user.is_active or not user.is_primary_admin:
        raise HTTPException(403, "Only the primary clinic administrator can manage server migration.")


def _target_clinic_is_initialized(session_factory) -> bool:
    with session_factory() as db:
        return db.scalar(select(User.id).limit(1)) is not None


def _write_migration_chunk(stream, chunk: bytes) -> None:
    written = stream.write(chunk)
    if written != len(chunk):
        raise OSError(f"Short write while staging migration package: {written}/{len(chunk)} bytes")


def _flush_and_sync_migration_stream(stream) -> None:
    stream.flush()
    os.fsync(stream.fileno())


def _stage_migration_backup_file(path: Path, expected_sha256: str, passphrase: str):
    with path.open("rb") as staged:
        return stage_verified_migration_backup(
            staged,
            expected_sha256=expected_sha256,
            passphrase=passphrase,
            database_url=DATABASE_URL,
            data_dir=DATA_DIR,
            max_bytes=MAX_ARCHIVE_BYTES,
        )


def _local_ipv4_addresses() -> set[str]:
    addresses: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET, socket.SOCK_DGRAM):
            candidate = info[4][0]
            parsed = ipaddress.ip_address(candidate)
            if parsed.is_private and not parsed.is_loopback and not parsed.is_link_local:
                addresses.add(candidate)
    except OSError:
        pass
    # Resolve the interface selected for outbound traffic as a fallback on
    # Windows machines whose hostname has no usable A record.
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            probe.connect(("192.0.2.1", 9))
            candidate = probe.getsockname()[0]
            parsed = ipaddress.ip_address(candidate)
            if parsed.is_private and not parsed.is_loopback and not parsed.is_link_local:
                addresses.add(candidate)
        finally:
            probe.close()
    except OSError:
        pass
    return addresses


def _validate_discovery_response(raw: bytes, nonce: str) -> dict | None:
    if not raw or len(raw) > DISCOVERY_MAX_RESPONSE_BYTES:
        return None
    try:
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            return None
        if (
            value.get("protocol") != DISCOVERY_PROTOCOL
            or value.get("version") != 1
            or value.get("type") != "response"
            or value.get("nonce") != nonce
            or value.get("hostname") != "vetmed.local"
        ):
            return None
        api_port = value.get("api_port")
        if type(api_port) is not int or not 1 <= api_port <= 65535:
            return None
        cert_der = base64.b64decode(value.get("ca_certificate", ""), validate=True)
        if not 128 <= len(cert_der) <= 8192:
            return None
        digest = hashlib.sha256(cert_der).hexdigest().upper()
        if not secrets.compare_digest(digest, str(value.get("ca_sha256", "")).upper()):
            return None
        from cryptography import x509
        certificate = x509.load_der_x509_certificate(cert_der)
        constraints = certificate.extensions.get_extension_for_class(x509.BasicConstraints).value
        if not constraints.ca or certificate.not_valid_after_utc.timestamp() <= time.time():
            return None
        return {
            "hostname": "vetmed.local",
            "api_port": api_port,
            "ca_sha256": digest,
            "verification_code": digest[-16:],
        }
    except Exception:
        return None


def _discover_clinic_peers(timeout_seconds: float = 1.8) -> list[dict]:
    local_addresses = _local_ipv4_addresses()
    if not local_addresses:
        return []
    local_ca_fingerprint = None
    try:
        from .discovery import _load_der_ca_certificate
        ca_path = Path(__file__).resolve().parents[1] / "certs" / "vetmed-root-ca.crt.pem"
        local_ca_fingerprint = hashlib.sha256(_load_der_ca_certificate(ca_path)).hexdigest().upper()
    except (OSError, ValueError):
        pass
    bind_addresses = sorted(local_addresses)
    nonce = secrets.token_hex(16)
    probe = json.dumps({
        "protocol": DISCOVERY_PROTOCOL,
        "version": 1,
        "type": "probe",
        "nonce": nonce,
    }, separators=(",", ":")).encode("ascii")
    sockets: list[socket.socket] = []
    found: dict[str, dict] = {}
    try:
        for local_address in bind_addresses:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.bind((local_address, 0))
                sock.setblocking(False)
                sock.sendto(probe, ("255.255.255.255", DISCOVERY_PORT))
                sockets.append(sock)
            except OSError:
                sock.close()
        if not sockets:
            return []

        deadline = time.monotonic() + max(0.4, min(timeout_seconds, 3.0))
        next_probe = time.monotonic() + 0.4
        while time.monotonic() < deadline:
            now = time.monotonic()
            if now >= next_probe:
                for sock in sockets:
                    try:
                        sock.sendto(probe, ("255.255.255.255", DISCOVERY_PORT))
                    except OSError:
                        continue
                next_probe = now + 0.4
            readable, _, _ = socket_select.select(sockets, [], [], min(0.2, max(0.0, deadline - now)))
            for sock in readable:
                try:
                    raw, peer = sock.recvfrom(DISCOVERY_MAX_RESPONSE_BYTES + 1)
                except OSError:
                    continue
                address = peer[0]
                try:
                    parsed_address = ipaddress.ip_address(address)
                except ValueError:
                    continue
                if address in local_addresses or not parsed_address.is_private or parsed_address.is_loopback or parsed_address.is_link_local:
                    continue
                valid = _validate_discovery_response(raw, nonce)
                if valid is None or (local_ca_fingerprint and valid["ca_sha256"] == local_ca_fingerprint):
                    continue
                found[address] = {"ip_address": address, **valid}
    finally:
        for sock in sockets:
            sock.close()
    return sorted(found.values(), key=lambda item: item["ip_address"])


@router.get("/api/server-migration/status")
def get_server_migration_status(user: User = Depends(get_current_user)):
    _require_primary_admin(user)
    pending = MIGRATION_DIRECTORY / "pending-server-transfer.vmbak"
    return {
        "production": APP_ENV == "production",
        "receiver_prepared": TOKEN_FILE.is_file() and not TOKEN_FILE.is_symlink(),
        "receiver_processing": Path(str(TOKEN_FILE) + ".processing").is_file(),
        "pending_restore": pending.is_file() and not pending.is_symlink(),
        "server_database": "PostgreSQL" if DATABASE_URL.lower().startswith("postgresql") else "Development database",
        "can_manage": True,
    }


@router.post("/api/server-migration/discover-targets")
async def discover_server_migration_targets(user: User = Depends(get_current_user)):
    _require_primary_admin(user)
    if APP_ENV != "production":
        raise HTTPException(409, "LAN server discovery is available from an installed production clinic server.")
    targets = await asyncio.to_thread(_discover_clinic_peers)
    return {"targets": targets, "discovery_port": DISCOVERY_PORT, "timeout_seconds": 1.8}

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
    if len(supplied_token) != 64 or any(char not in "0123456789abcdefABCDEF" for char in supplied_token):
        raise HTTPException(401, "Migration receiver token is invalid.")
    if len(expected_sha256) != 64 or any(char not in "0123456789abcdefABCDEF" for char in expected_sha256):
        raise HTTPException(422, "Migration package SHA-256 header is invalid.")
    # A 256-codepoint passphrase can occupy at most 1024 UTF-8 bytes.
    # Reject oversized base64 headers before allocating decoded data.
    if len(passphrase_encoded) > 1368:
        raise HTTPException(422, "Migration passphrase header is too large.")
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
    if await run_in_threadpool(_target_clinic_is_initialized, factory):
        raise HTTPException(409, "Target clinic already has user accounts. Refusing to overwrite an initialized clinic.")

    if TOKEN_FILE.is_symlink() or not TOKEN_FILE.is_file():
        raise HTTPException(409, "This target is not prepared to receive a server migration.")
    try:
        claimed_token = await run_in_threadpool(claim_receiver_token, TOKEN_FILE, supplied_token)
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
            write_buffer = bytearray()
            async for chunk in request.stream():
                if not chunk:
                    continue
                received += len(chunk)
                if received > MAX_ARCHIVE_BYTES:
                    raise HTTPException(413, "Migration package exceeds the maximum supported size.")
                offset = 0
                while offset < len(chunk):
                    available = MIGRATION_FILE_WRITE_BUFFER_BYTES - len(write_buffer)
                    take = min(available, len(chunk) - offset)
                    write_buffer.extend(chunk[offset:offset + take])
                    offset += take
                    if len(write_buffer) == MIGRATION_FILE_WRITE_BUFFER_BYTES:
                        await run_in_threadpool(_write_migration_chunk, stream, bytes(write_buffer))
                        write_buffer.clear()
            if write_buffer:
                await run_in_threadpool(_write_migration_chunk, stream, bytes(write_buffer))
            await run_in_threadpool(_flush_and_sync_migration_stream, stream)

        receipt = await run_in_threadpool(
            _stage_migration_backup_file,
            temporary_path,
            expected_sha256,
            passphrase,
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
        try:
            if temporary_path is not None:
                await run_in_threadpool(temporary_path.unlink, missing_ok=True)
        finally:
            await run_in_threadpool(release_receiver_token_claim, claimed_token, consume=consumed)
