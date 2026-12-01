from __future__ import annotations

from pathlib import Path


def _repository_root() -> Path:
    return Path(__file__).resolve().parents[3]


def test_cloud_docker_image_contains_postgresql_17_dump_and_restore_tools():
    dockerfile = (_repository_root() / "apps" / "server" / "Dockerfile").read_text(encoding="utf-8")
    assert "python:3.12-slim-bookworm" in dockerfile
    assert "bookworm-pgdg" in dockerfile
    assert "postgresql-client-17" in dockerfile
    assert "pg_dump --version" in dockerfile
    assert "pg_restore --version" in dockerfile
    assert "USER vetmed" in dockerfile
    assert "exec uvicorn app.main:app" in dockerfile


def test_render_blueprint_uses_docker_and_private_s3_archive_secrets():
    blueprint = (_repository_root() / "render.yaml").read_text(encoding="utf-8")
    assert "runtime: docker" in blueprint
    assert "dockerfilePath: ./apps/server/Dockerfile" in blueprint
    assert "dockerContext: ." in blueprint
    assert "autoDeployTrigger: off" in blueprint
    assert "VETMED_BACKUP_STORAGE_BACKEND" in blueprint
    assert "value: s3" in blueprint
    assert "VETMED_BACKUP_S3_SECRET_ACCESS_KEY" in blueprint
    assert "sync: false" in blueprint



def test_cloud_startup_schema_adoption_accepts_latest_sync_security_revision():
    adoption = (
        _repository_root() / "apps" / "server" / "scripts" / "adopt_supabase_schema.py"
    ).read_text(encoding="utf-8")
    migration = (
        _repository_root() / "apps" / "server" / "migrations" / "versions"
        / "0018_cloud_sync_table_security.py"
    )
    assert migration.is_file()
    assert 'LATEST_REVISION = "0018_cloud_sync_table_security"' in adoption
    assert '"0017_sync_transport_integrity"' in adoption



def test_cloud_readiness_checks_configured_remote_archive_store():
    main_source = (
        _repository_root() / "apps" / "server" / "app" / "main.py"
    ).read_text(encoding="utf-8")
    readiness = main_source.split('@app.get("/health/ready")', 1)[1].split(
        "\n\n", 1
    )[0]
    assert 'BACKUP_STORAGE_BACKEND == "s3"' in readiness
    assert "_get_s3_backup_store().check_read_health()" in readiness
