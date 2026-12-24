from __future__ import annotations


def test_staff_authentication_is_username_password_and_admin_provisioned(client, admin_headers):
    # Email and phone are deliberately not authentication identifiers.
    email_login = client.post(
        "/api/auth/login",
        json={"email": "staff@example.test", "password": "StaffPass!2026"},
    )
    phone_login = client.post(
        "/api/auth/login",
        json={"phone": "+201000000000", "password": "StaffPass!2026"},
    )
    assert email_login.status_code == 422
    assert phone_login.status_code == 422

    # There is no public self-service registration or external identity flow.
    self_registration = client.post(
        "/api/users",
        json={
            "username": "self-service",
            "full_name": "Self Service",
            "password": "StrongPass!2026",
        },
    )
    assert self_registration.status_code == 401
    for path in ("/api/auth/register", "/api/auth/otp", "/api/auth/google"):
        response = client.post(path, json={})
        assert response.status_code == 404

    # An administrator provisions the account, after which username/password works.
    created = client.post(
        "/api/users",
        headers=admin_headers,
        json={
            "username": "desk-user",
            "full_name": "Reception User",
            "password": "ReceptionPass!2026",
        },
    )
    assert created.status_code == 200, created.text
    assert created.json()["username"] == "desk-user"

    email_sign_in = client.post(
        "/api/auth/login",
        json={"email": "staff@example.test", "password": "ReceptionPass!2026"},
    )
    phone_sign_in = client.post(
        "/api/auth/login",
        json={"phone": "+201000000000", "password": "ReceptionPass!2026"},
    )
    username_sign_in = client.post(
        "/api/auth/login",
        json={"username": "desk-user", "password": "ReceptionPass!2026"},
    )
    assert email_sign_in.status_code == 422
    assert phone_sign_in.status_code == 422
    assert username_sign_in.status_code == 200, username_sign_in.text


def test_login_throttle_is_case_insensitive_for_the_same_account(client):
    from app.security import login_throttled, record_login_attempt

    factory = client.app.state.test_session_factory
    address = "192.0.2.45"
    with factory() as db:
        for _ in range(8):
            record_login_attempt(db, "Desk-User", address, False)
        db.commit()
        assert login_throttled(db, "dEsK-uSeR", address) is True


def test_session_expiry_normalizes_existing_timezone_offset():
    from datetime import datetime, timedelta, timezone
    from app.security import _utc_datetime

    local_expiry = datetime(2026, 12, 9, 15, 30, tzinfo=timezone(timedelta(hours=3)))
    assert _utc_datetime(local_expiry) == datetime(2026, 12, 9, 12, 30, tzinfo=timezone.utc)



def test_blocked_login_requests_do_not_extend_attempt_history(client):
    from sqlalchemy import func, select

    from app.models import LoginAttempt

    for _ in range(8):
        response = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "WrongPassword!2026", "device_id": "THROTTLE-PC"},
        )
        assert response.status_code == 401, response.text

    for _ in range(20):
        response = client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "WrongPassword!2026", "device_id": "THROTTLE-PC"},
        )
        assert response.status_code == 429, response.text

    with client.app.state.test_session_factory() as db:
        count = db.scalar(select(func.count()).select_from(LoginAttempt)) or 0
    assert count == 8


def test_expired_login_attempts_are_pruned_on_the_next_login(client):
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import func, select

    from app.models import LoginAttempt

    factory = client.app.state.test_session_factory
    with factory() as db:
        db.add(LoginAttempt(
            username="admin",
            ip_address="192.0.2.77",
            succeeded=False,
            attempted_at=datetime.now(timezone.utc) - timedelta(minutes=16),
        ))
        db.commit()

    response = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "StrongPass!2026", "device_id": "CLEANUP-PC"},
    )
    assert response.status_code == 200, response.text

    with factory() as db:
        count = db.scalar(select(func.count()).select_from(LoginAttempt)) or 0
    assert count == 0




def test_expired_login_attempt_cleanup_is_bounded(client):
    from datetime import datetime, timedelta, timezone

    from sqlalchemy import func, select

    from app.models import LoginAttempt
    from app.security import prune_login_attempts

    factory = client.app.state.test_session_factory
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=15)
    address = "192.0.2.79"
    with factory() as db:
        db.add_all([
            LoginAttempt(
                username=f"expired-{index}",
                ip_address=address,
                succeeded=False,
                attempted_at=now - timedelta(minutes=16, seconds=index),
            )
            for index in range(501)
        ])
        db.add(LoginAttempt(
            username="still-active",
            ip_address=address,
            succeeded=False,
            attempted_at=now - timedelta(minutes=14),
        ))
        db.commit()

        removed = prune_login_attempts(db, now=now)
        db.commit()

    with factory() as db:
        stale_remaining = db.scalar(
            select(func.count()).select_from(LoginAttempt).where(
                LoginAttempt.ip_address == address,
                LoginAttempt.attempted_at < cutoff,
            )
        ) or 0
        active_remaining = db.scalar(
            select(func.count()).select_from(LoginAttempt).where(
                LoginAttempt.ip_address == address,
                LoginAttempt.attempted_at >= cutoff,
            )
        ) or 0

    assert removed == 500
    assert stale_remaining == 1
    assert active_remaining == 1

def test_postgres_login_throttle_locks_are_stable_and_cover_account_and_ip():
    from app.security import acquire_login_throttle_locks

    class Dialect:
        name = "postgresql"

    class Bind:
        dialect = Dialect()

    class FakeSession:
        def __init__(self):
            self.lock_keys = []

        def get_bind(self):
            return Bind()

        def execute(self, statement, parameters):
            self.lock_keys.append(parameters["lock_key"])

    first = FakeSession()
    acquire_login_throttle_locks(first, "Desk-User", "192.0.2.45")
    assert len(first.lock_keys) == 2
    assert first.lock_keys == sorted(first.lock_keys)

    same_account = FakeSession()
    acquire_login_throttle_locks(same_account, "dEsK-uSeR", "192.0.2.46")
    same_ip = FakeSession()
    acquire_login_throttle_locks(same_ip, "another-user", "192.0.2.45")

    assert set(first.lock_keys).intersection(same_account.lock_keys)
    assert set(first.lock_keys).intersection(same_ip.lock_keys)

def test_login_attempt_indexes_cover_throttle_queries():
    from app.models import LoginAttempt

    names = {index.name for index in LoginAttempt.__table__.indexes}
    assert "ix_login_attempts_ip_attempted_at" in names
    assert "ix_login_attempts_username_ip_attempted_at" in names
