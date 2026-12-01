from __future__ import annotations

import hashlib
import json
from contextlib import nullcontext

from app import cloud_backup


class _FakeSupabaseStorage:
    backend_name = "supabase"

    def __init__(self):
        self.objects = {
            ("medical-attachments", "pet-1/report.pdf"): (
                b"%PDF-private-clinic-file", "application/pdf"
            ),
            ("profile-photos", "owner-1/avatar.png"): (
                b"\x89PNG\r\n\x1a\nprivate-photo", "image/png"
            ),
        }

    def list_objects(self, database_url):
        return [
            {
                "bucket": bucket,
                "name": name,
                "content_type": content_type,
                "size_bytes": len(content),
            }
            for (bucket, name), (content, content_type) in sorted(self.objects.items())
        ]

    def get(self, bucket, name):
        return self.objects[(bucket, name)][0]

    def put(self, bucket, name, content, content_type, *, upsert=False):
        assert upsert is True
        self.objects[(bucket, name)] = (content, content_type)

    def delete(self, bucket, name):
        self.objects.pop((bucket, name))


def test_cloud_backup_encrypts_public_schema_dump_and_all_private_objects(
    tmp_path, monkeypatch
):
    storage = _FakeSupabaseStorage()

    def fake_dump(folder, database_url):
        target = folder / "database-public.dump"
        target.write_bytes(b"mock-postgres-public-schema-dump")
        return target.name, "postgresql"

    monkeypatch.setattr(cloud_backup, "_dump_supabase_public_schema", fake_dump)
    monkeypatch.setattr(cloud_backup, "coordinated_backup_lock", lambda database_url: nullcontext())

    backup = cloud_backup.create_supabase_backup(
        tmp_path / "backups",
        "postgresql+psycopg://postgres:secret@localhost:5432/vetmed",
        "Long-Backup-Passphrase-2026",
        storage,
    )

    assert backup.is_file()
    assert backup.read_bytes()[:6] == b"VMBK02"
    output = tmp_path / "verified"
    output.mkdir()
    outer_manifest = cloud_backup.decrypt_backup(backup, "Long-Backup-Passphrase-2026", output)
    payload = output / "payload"
    info = json.loads((payload / "backup-info.json").read_text(encoding="utf-8"))
    storage_manifest = json.loads(
        (payload / "supabase-storage-manifest.json").read_text(encoding="utf-8")
    )

    assert info["database_engine"] == "postgresql"
    assert info["database_scope"] == "public"
    assert info["storage_backend"] == "supabase"
    assert info["storage_object_count"] == 2
    assert storage_manifest["object_count"] == 2
    assert len(outer_manifest["files"]) >= 4
    for entry in storage_manifest["objects"]:
        stored_file = payload / entry["file_path"]
        content = stored_file.read_bytes()
        assert len(content) == entry["size_bytes"]
        assert hashlib.sha256(content).hexdigest() == entry["sha256"]
    assert (payload / "supabase-storage/medical-attachments/pet-1/report.pdf").read_bytes() == b"%PDF-private-clinic-file"


def test_cloud_backup_rejects_unsafe_nested_storage_keys(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        cloud_backup._safe_key_parts("../escape.pdf")
    with pytest.raises(ValueError):
        cloud_backup._safe_key_parts("folder//empty.pdf")
    with pytest.raises(ValueError):
        cloud_backup._safe_key_parts("folder\\escape.pdf")
    with pytest.raises(ValueError):
        cloud_backup._safe_key_parts("CON/report.pdf")
    with pytest.raises(ValueError):
        cloud_backup._safe_key_parts("patient-1/report.pdf:stream")


def test_cloud_restore_reconciles_objects_and_removes_stale_files(tmp_path):
    storage = _FakeSupabaseStorage()
    replacement = tmp_path / "new-document.pdf"
    replacement.write_bytes(b"%PDF-new-file")
    entries = [
        {
            "bucket": "medical-attachments",
            "name": "visit-7/new-document.pdf",
            "content_type": "application/pdf",
            "size_bytes": len(b"%PDF-new-file"),
            "absolute_path": replacement,
        }
    ]

    cloud_backup._reconcile_supabase_objects(
        storage,
        "postgresql+psycopg://postgres:secret@localhost:5432/vetmed",
        entries,
    )

    assert storage.objects == {
        ("medical-attachments", "visit-7/new-document.pdf"): (
            b"%PDF-new-file", "application/pdf"
        )
    }


def test_cloud_backup_tools_require_postgres_17_or_newer(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(cloud_backup.shutil, "which", lambda executable: f"/usr/bin/{executable}")
    monkeypatch.setattr(
        cloud_backup.subprocess,
        "run",
        lambda command, **kwargs: SimpleNamespace(
            returncode=0,
            stdout=f"{command[0]} (PostgreSQL) 17.3",
            stderr="",
        ),
    )
    assert cloud_backup.cloud_backup_tools_available() is True

    monkeypatch.setattr(
        cloud_backup.subprocess,
        "run",
        lambda command, **kwargs: SimpleNamespace(
            returncode=0,
            stdout=f"{command[0]} (PostgreSQL) 16.9",
            stderr="",
        ),
    )
    assert cloud_backup.cloud_backup_tools_available() is False
