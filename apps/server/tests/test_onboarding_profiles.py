from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app, bootstrap
from app.schemas import BootstrapIn


@pytest.fixture()
def empty_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with SessionFactory() as db:
            yield db

    previous_override = app.dependency_overrides.get(get_db)
    previous_factory = getattr(app.state, "test_session_factory", None)
    app.dependency_overrides[get_db] = override_get_db
    app.state.test_session_factory = SessionFactory
    try:
        with TestClient(app, client=("127.0.0.1", 12345)) as test_client:
            yield test_client
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override
        if previous_factory is None:
            if hasattr(app.state, "test_session_factory"):
                del app.state.test_session_factory
        else:
            app.state.test_session_factory = previous_factory
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_first_admin_is_created_without_activation_token_and_only_once(empty_client):
    status = empty_client.get("/api/bootstrap/status")
    assert status.status_code == 200
    assert status.json() == {"available": True}

    payload = {
        "username": "clinic-doctor",
        "full_name": "Clinic Doctor",
        "email": "doctor@example.test",
        "phone": "+201000000001",
        "job_title": "Veterinarian",
        "department": "Clinical",
        "password": "VeryStrongPass!2026",
    }
    created = empty_client.post("/api/bootstrap", json=payload)
    assert created.status_code == 200, created.text
    user = created.json()
    assert user["is_admin"] is True
    assert user["is_primary_admin"] is True
    assert user["email"] == "doctor@example.test"
    assert user["phone"] == "+201000000001"
    assert user["job_title"] == "Veterinarian"
    assert user["department"] == "Clinical"

    assert empty_client.get("/api/bootstrap/status").json() == {"available": False}
    duplicate = empty_client.post("/api/bootstrap", json=payload)
    assert duplicate.status_code == 409


def test_bootstrap_rejects_non_loopback_clients():
    payload = BootstrapIn(
        username="remote-admin",
        full_name="Remote Admin",
        email="remote@example.test",
        phone="+201000000002",
        job_title="Veterinarian",
        password="VeryStrongPass!2026",
    )
    request = type("RequestStub", (), {"client": type("ClientStub", (), {"host": "192.0.2.10"})()})()
    from fastapi import HTTPException
    from unittest.mock import MagicMock

    with pytest.raises(HTTPException) as error:
        bootstrap(payload, request, MagicMock())
    assert error.value.status_code == 403


def test_primary_admin_approves_additional_managers_and_only_admins_create_staff(client, admin_headers, staff_headers):
    staff_response = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "username": "reception-01",
            "full_name": "Reception One",
            "email": "reception@example.test",
            "phone": "+201000000010",
            "job_title": "Receptionist",
            "department": "Reception",
            "password": "ReceptionStrong!2026",
        },
    )
    assert staff_response.status_code == 200, staff_response.text
    assert staff_response.json()["email"] == "reception@example.test"
    assert staff_response.json()["phone"] == "+201000000010"
    assert staff_response.json()["job_title"] == "Receptionist"
    assert staff_response.json()["department"] == "Reception"

    manager_response = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "username": "secondary-manager",
            "full_name": "Secondary Manager",
            "email": "manager@example.test",
            "phone": "+201000000011",
            "job_title": "Clinic Manager",
            "password": "ManagerStrong!2026",
            "is_admin": True,
        },
    )
    assert manager_response.status_code == 200, manager_response.text
    manager = client.post(
        "/api/auth/login",
        json={"username": "secondary-manager", "password": "ManagerStrong!2026"},
    )
    assert manager.status_code == 200, manager.text
    manager_headers = {"Authorization": f"Bearer {manager.json()['access_token']}"}

    denied_manager = client.post(
        "/api/users",
        headers=manager_headers,
        json={
            "username": "unapproved-manager",
            "full_name": "Unapproved Manager",
            "password": "AnotherStrong!2026",
            "is_admin": True,
        },
    )
    assert denied_manager.status_code == 403

    denied_staff = client.post(
        "/api/users",
        headers=staff_headers,
        json={
            "username": "self-created",
            "full_name": "Self Created",
            "password": "NoSelfSignup!2026",
        },
    )
    assert denied_staff.status_code == 403


def test_user_email_is_unique_case_insensitively(client, admin_headers):
    first = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "username": "staff-email-one",
            "full_name": "Staff Email One",
            "email": "CaseSensitive@example.test",
            "password": "FirstStrongPass!2026",
        },
    )
    assert first.status_code == 200, first.text

    duplicate = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "username": "staff-email-two",
            "full_name": "Staff Email Two",
            "email": "casesensitive@EXAMPLE.test",
            "password": "SecondStrongPass!2026",
        },
    )
    assert duplicate.status_code == 409


def test_user_profile_migration_adds_columns_without_losing_existing_accounts(tmp_path, monkeypatch):
    from alembic import command
    from alembic.config import Config
    from pathlib import Path
    from app import config as app_config

    server_root = Path(__file__).resolve().parents[1]
    database_url = f"sqlite:///{tmp_path / 'profile-migration.db'}"
    monkeypatch.setattr(app_config, "DATABASE_URL", database_url)
    monkeypatch.setenv("VETMED_DATABASE_URL", database_url)
    monkeypatch.setenv("VETMED_MIGRATION_DATABASE_URL", database_url)
    cfg = Config(str(server_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(server_root / "migrations"))
    cfg.set_main_option("prepend_sys_path", str(server_root))
    cfg.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(cfg, "0017_login_throttle_indexes")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            columns = {column["name"] for column in inspect(connection).get_columns("users")}
            for name in ("email", "phone", "job_title", "department"):
                if name in columns:
                    connection.exec_driver_sql(f"ALTER TABLE users DROP COLUMN {name}")
            indexes = {index["name"] for index in inspect(connection).get_indexes("users")}
            if "uq_users_email_lower" in indexes:
                connection.exec_driver_sql("DROP INDEX uq_users_email_lower")
            connection.execute(
                text(
                    "INSERT INTO users "
                    "(username, full_name, password_hash, is_admin, is_primary_admin, must_change_password, is_active, created_at) "
                    "VALUES ('legacy-manager', 'Legacy Manager', 'existing-hash', 1, 1, 0, 1, '2026-12-01T00:00:00+00:00')"
                )
            )
        command.upgrade(cfg, "0018_user_profile_details")
        with engine.connect() as connection:
            row = connection.execute(
                text("SELECT username, full_name, password_hash, is_primary_admin FROM users WHERE username='legacy-manager'")
            ).mappings().one()
            assert row["username"] == "legacy-manager"
            assert row["full_name"] == "Legacy Manager"
            assert row["password_hash"] == "existing-hash"
            assert row["is_primary_admin"] is True
            after_columns = {column["name"] for column in inspect(connection).get_columns("users")}
            assert {"email", "phone", "job_title", "department"} <= after_columns
            after_indexes = {index["name"] for index in inspect(connection).get_indexes("users")}
            assert "uq_users_email_lower" in after_indexes
    finally:
        engine.dispose()
