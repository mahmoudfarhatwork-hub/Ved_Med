from __future__ import annotations

import hashlib
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

_FILENAME_PATTERN = re.compile(r"VetMed_[0-9]{8}_[0-9]{6}_[0-9]{6}\.vmbak\Z")
_BUCKET_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]\Z")


class BackupArchiveError(RuntimeError):
    """A remote backup archive operation failed without exposing credentials."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class S3CompatibleBackupStore:
    """Private S3-compatible archive store; compatible with Cloudflare R2.

    The archive itself remains VMBK02 encrypted before it reaches this store.
    Credentials are loaded only by the server process and are never returned
    through API responses or written to application logs.
    """

    def __init__(
        self,
        *,
        endpoint_url: str,
        bucket: str,
        access_key_id: str,
        secret_access_key: str,
        region: str = "auto",
        prefix: str = "vetmed-backups",
        client=None,
    ):
        parsed = urlsplit((endpoint_url or "").strip())
        try:
            parsed.port
        except ValueError:
            raise ValueError("Backup S3 endpoint has an invalid port") from None
        if (
            parsed.scheme.lower() != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Backup S3 endpoint must be a valid HTTPS origin")
        if not _BUCKET_PATTERN.fullmatch(bucket or ""):
            raise ValueError("Backup S3 bucket name is invalid")
        if not access_key_id or not secret_access_key:
            raise ValueError("Backup S3 access credentials are required")
        clean_prefix = (prefix or "").strip().strip("/")
        if (
            not clean_prefix
            or "\\" in clean_prefix
            or "\x00" in clean_prefix
            or any(part in {"", ".", ".."} for part in clean_prefix.split("/"))
        ):
            raise ValueError("Backup S3 prefix is invalid")

        self.endpoint_url = f"https://{parsed.netloc}"
        self.bucket = bucket
        self.prefix = clean_prefix + "/"
        self.region = region or "auto"
        self.access_key_id = access_key_id
        self.secret_access_key = secret_access_key
        self._client = client

    def _client_instance(self):
        if self._client is None:
            try:
                import boto3
                from botocore.config import Config
            except ImportError as exc:
                raise BackupArchiveError("boto3 is required for S3-compatible backup storage") from exc
            self._client = boto3.client(
                service_name="s3",
                endpoint_url=self.endpoint_url,
                aws_access_key_id=self.access_key_id,
                aws_secret_access_key=self.secret_access_key,
                region_name=self.region,
                config=Config(
                    signature_version="s3v4",
                    connect_timeout=10,
                    read_timeout=120,
                    retries={"max_attempts": 5, "mode": "standard"},
                    s3={"addressing_style": "path"},
                ),
            )
        return self._client

    def _key(self, filename: str) -> str:
        if not isinstance(filename, str) or not _FILENAME_PATTERN.fullmatch(filename):
            raise ValueError("Invalid backup filename")
        return self.prefix + filename

    @property
    def destination(self) -> str:
        return f"s3://{self.bucket}/{self.prefix}"

    def check_read_health(self) -> None:
        try:
            client = self._client_instance()
            client.head_bucket(Bucket=self.bucket)
            client.list_objects_v2(Bucket=self.bucket, Prefix=self.prefix, MaxKeys=1)
        except Exception:
            raise BackupArchiveError(
                "The configured backup bucket is unavailable or list access was denied"
            ) from None

    def check_write_health(self) -> None:
        self.check_read_health()
        client = self._client_instance()
        key = self.prefix + ".vetmed-healthcheck-" + uuid.uuid4().hex
        created = False
        try:
            client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=b"vetmed-backup-storage-healthcheck",
                ContentType="application/octet-stream",
            )
            created = True
            client.delete_object(Bucket=self.bucket, Key=key)
            created = False
        except Exception:
            if created:
                try:
                    client.delete_object(Bucket=self.bucket, Key=key)
                except Exception:
                    pass
            raise BackupArchiveError(
                "The configured backup bucket lacks required write or delete permissions"
            ) from None

    def check_health(self) -> None:
        """Backward-compatible full write/read/delete check."""
        self.check_write_health()

    def list_backups(self) -> list[dict]:
        try:
            client = self._client_instance()
            paginator = client.get_paginator("list_objects_v2")
            items = []
            for page in paginator.paginate(Bucket=self.bucket, Prefix=self.prefix):
                for item in page.get("Contents", []):
                    key = item.get("Key", "")
                    if not isinstance(key, str) or not key.startswith(self.prefix):
                        continue
                    filename = key[len(self.prefix):]
                    if not _FILENAME_PATTERN.fullmatch(filename):
                        continue
                    modified = item.get("LastModified")
                    if not isinstance(modified, datetime):
                        modified = datetime.fromtimestamp(0, timezone.utc)
                    elif modified.tzinfo is None:
                        modified = modified.replace(tzinfo=timezone.utc)
                    items.append({
                        "filename": filename,
                        "size_bytes": int(item.get("Size", 0)),
                        "modified_at": modified.astimezone(timezone.utc),
                    })
            items.sort(key=lambda row: row["modified_at"], reverse=True)
            return items
        except BackupArchiveError:
            raise
        except Exception:
            raise BackupArchiveError("Could not list encrypted backup archives from remote storage") from None

    def upload_file(self, source: Path) -> dict:
        source = Path(source)
        if source.is_symlink() or not source.is_file():
            raise ValueError("Backup source file is unavailable or unsafe")
        filename = source.name
        key = self._key(filename)
        digest = _sha256(source)
        try:
            self._client_instance().upload_file(
                str(source),
                self.bucket,
                key,
                ExtraArgs={
                    "ContentType": "application/octet-stream",
                    "Metadata": {"sha256": digest},
                },
            )
            head = self._client_instance().head_object(Bucket=self.bucket, Key=key)
            if int(head.get("ContentLength", -1)) != source.stat().st_size:
                raise BackupArchiveError("Remote backup size does not match the uploaded archive")
            remote_digest = (head.get("Metadata") or {}).get("sha256")
            if remote_digest and remote_digest.lower() != digest:
                raise BackupArchiveError("Remote backup checksum does not match the uploaded archive")
            modified = head.get("LastModified") or datetime.now(timezone.utc)
            if modified.tzinfo is None:
                modified = modified.replace(tzinfo=timezone.utc)
            return {
                "filename": filename,
                "size_bytes": source.stat().st_size,
                "sha256": digest,
                "modified_at": modified.astimezone(timezone.utc),
            }
        except BackupArchiveError:
            raise
        except Exception:
            raise BackupArchiveError("Could not upload the encrypted backup archive to remote storage") from None

    def download_file(self, filename: str, destination: Path) -> dict:
        key = self._key(filename)
        destination = Path(destination)
        if destination.exists() or destination.is_symlink():
            raise ValueError("Backup download destination already exists")
        try:
            client = self._client_instance()
            head = client.head_object(Bucket=self.bucket, Key=key)
            destination.parent.mkdir(parents=True, exist_ok=True)
            client.download_file(self.bucket, key, str(destination))
            if not destination.is_file() or destination.is_symlink():
                raise BackupArchiveError("Remote backup download did not create a regular file")
            expected_size = int(head.get("ContentLength", -1))
            if destination.stat().st_size != expected_size:
                destination.unlink(missing_ok=True)
                raise BackupArchiveError("Downloaded backup size does not match remote metadata")
            expected_digest = (head.get("Metadata") or {}).get("sha256")
            digest = _sha256(destination)
            if expected_digest and digest.lower() != expected_digest.lower():
                destination.unlink(missing_ok=True)
                raise BackupArchiveError("Downloaded backup checksum does not match remote metadata")
            modified = head.get("LastModified") or datetime.now(timezone.utc)
            if modified.tzinfo is None:
                modified = modified.replace(tzinfo=timezone.utc)
            return {
                "filename": filename,
                "size_bytes": expected_size,
                "sha256": digest,
                "modified_at": modified.astimezone(timezone.utc),
            }
        except BackupArchiveError:
            raise
        except Exception:
            destination.unlink(missing_ok=True)
            raise BackupArchiveError("Could not download the encrypted backup archive from remote storage") from None

    def delete(self, filename: str) -> None:
        key = self._key(filename)
        try:
            self._client_instance().delete_object(Bucket=self.bucket, Key=key)
        except Exception:
            raise BackupArchiveError("Could not delete the remote backup archive") from None
