from __future__ import annotations

"""Shared-clinic LAN acceptance: one API/PostgreSQL server, two independent clients.

The clients are separate authenticated HTTP sessions, as Windows Desktop clients
are API consumers and do not host their own databases or FastAPI processes.
All records are synthetic and are written only to the dedicated CI database.
"""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER_DIR = ROOT / "apps" / "server"
BOOTSTRAP_ORIGIN = "tauri://localhost"
ADMIN_PASSWORD = "Shared-Clinic-Admin-Only-2026!"
CLIENTS = (
    {
        "username": "clinic-client-a",
        "name": "Clinic Client A",
        "temp_password": "Temp-Client-A-Only-2026!",
        "new_password": "Permanent-Client-A-Only-2026!",
        "device_id": "CI-DESKTOP-CLIENT-A",
        "owner": {
            "full_name": "Synthetic Owner Alpha",
            "phone": "+201000000110",
            "email": "alpha@example.invalid",
            "address": "Synthetic CI record A",
        },
        "pet": {"name": "Sandbox Dog Alpha", "species": "Dog", "breed": "Mixed"},
    },
    {
        "username": "clinic-client-b",
        "name": "Clinic Client B",
        "temp_password": "Temp-Client-B-Only-2026!",
        "new_password": "Permanent-Client-B-Only-2026!",
        "device_id": "CI-DESKTOP-CLIENT-B",
        "owner": {
            "full_name": "Synthetic Owner Beta",
            "phone": "+201000000111",
            "email": "beta@example.invalid",
            "address": "Synthetic CI record B",
        },
        "pet": {"name": "Sandbox Cat Beta", "species": "Cat", "breed": "Domestic"},
    },
)
STAFF_PERMISSIONS = [
    {"permission_key": key, "allowed": True}
    for key in (
        "owners.view",
        "owners.create",
        "pets.view",
        "pets.create",
        "visits.view",
        "visits.create",
        "vitals.create",
        "diagnoses.create",
    )
]


@dataclass
class ApiServer:
    port: int
    database_url: str
    work_dir: Path
    process: subprocess.Popen | None = None
    log_path: Path | None = None
    log_handle: object | None = None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def environment(self) -> dict[str, str]:
        env = os.environ.copy()
        env.update(
            {
                "PYTHONPATH": str(SERVER_DIR),
                "VETMED_ENV": "development",
                "VETMED_DATABASE_URL": self.database_url,
                "VETMED_DATA_DIR": str(self.work_dir / "data"),
                "VETMED_SYNC_NODE_NAME": "Shared Clinic CI Server",
                "VETMED_BACKUP_STORAGE_BACKEND": "disabled",
                "VETMED_BOOTSTRAP_TOKEN": "",
            }
        )
        return env

    def start(self) -> None:
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.work_dir / "api.log"
        self.log_handle = self.log_path.open("w", encoding="utf-8")
        self.process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
                "--log-level",
                "warning",
            ],
            cwd=SERVER_DIR,
            env=self.environment(),
            stdout=self.log_handle,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.wait_ready()

    def stop(self) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        if self.log_handle:
            self.log_handle.close()
            self.log_handle = None

    def wait_ready(self, timeout_seconds: int = 90) -> None:
        deadline = time.monotonic() + timeout_seconds
        last_error = "not contacted"
        while time.monotonic() < deadline:
            if self.process and self.process.poll() is not None:
                break
            try:
                status, payload = request(self.base_url, "/health/ready", timeout=2)
                if (
                    status == 200
                    and isinstance(payload, dict)
                    and payload.get("status") == "ready"
                ):
                    return
                last_error = f"HTTP {status}: {payload}"
            except Exception as exc:  # server may still be booting
                last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(1)
        log_tail = ""
        if self.log_path and self.log_path.exists():
            log_tail = self.log_path.read_text(encoding="utf-8", errors="replace")[-8000:]
        raise RuntimeError(f"Shared-clinic API failed readiness: {last_error}\n{log_tail}")


def request(
    base_url: str,
    path: str,
    *,
    method: str = "GET",
    body: dict | list | None = None,
    token: str | None = None,
    origin: str | None = None,
    device_id: str | None = None,
    timeout: float = 12,
) -> tuple[int, dict | list | str]:
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if origin:
        headers["Origin"] = origin
    if device_id:
        headers["X-Device-ID"] = device_id
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        base_url + path, data=data, headers=headers, method=method
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = raw
        return exc.code, parsed


def require(
    result: tuple[int, dict | list | str],
    expected_status: int,
    label: str,
) -> dict | list | str:
    status, payload = result
    assert status == expected_status, f"{label}: expected {expected_status}, got {status}: {payload}"
    return payload


def login(base_url: str, username: str, password: str, device_id: str) -> str:
    payload = require(
        request(
            base_url,
            "/api/auth/login",
            method="POST",
            body={"username": username, "password": password, "device_id": device_id},
        ),
        200,
        f"login for {username}",
    )
    assert isinstance(payload, dict) and payload.get("access_token")
    return str(payload["access_token"])


def prepare_database(database_url: str, env: dict[str, str]) -> None:
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=SERVER_DIR,
        env={**env, "VETMED_DATABASE_URL": database_url},
        check=True,
        timeout=180,
    )


def reserve_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def create_staff(server: ApiServer, admin_token: str, client: dict) -> None:
    created = require(
        request(
            server.base_url,
            "/api/users",
            method="POST",
            token=admin_token,
            body={
                "username": client["username"],
                "full_name": client["name"],
                "password": client["temp_password"],
                "is_admin": False,
            },
        ),
        200,
        f"create {client['username']}",
    )
    assert isinstance(created, dict)
    assert created["must_change_password"] is True
    user_id = int(created["id"])
    require(
        request(
            server.base_url,
            f"/api/users/{user_id}/permissions",
            method="PUT",
            token=admin_token,
            body=STAFF_PERMISSIONS,
        ),
        200,
        f"grant clinic permissions to {client['username']}",
    )


def complete_first_login(server: ApiServer, client: dict) -> str:
    token = login(
        server.base_url,
        client["username"],
        client["temp_password"],
        client["device_id"],
    )
    # New staff must not access clinic records until the forced password change.
    require(
        request(
            server.base_url,
            "/api/owners",
            token=token,
        ),
        403,
        f"first-login restriction for {client['username']}",
    )
    changed = require(
        request(
            server.base_url,
            "/api/auth/change-password",
            method="POST",
            token=token,
            body={
                "current_password": client["temp_password"],
                "new_password": client["new_password"],
            },
        ),
        200,
        f"forced password change for {client['username']}",
    )
    assert isinstance(changed, dict) and changed["must_change_password"] is False
    require(
        request(
            server.base_url,
            "/api/finance/invoices",
            token=token,
        ),
        403,
        f"finance isolation for {client['username']}",
    )
    return token


def create_clinic_records(server: ApiServer, client: dict, token: str) -> dict[str, int]:
    owner = require(
        request(
            server.base_url,
            "/api/owners",
            method="POST",
            token=token,
            body=client["owner"],
            device_id=client["device_id"],
        ),
        200,
        f"{client['username']} create owner",
    )
    pet = require(
        request(
            server.base_url,
            f"/api/owners/{owner['id']}/pets",
            method="POST",
            token=token,
            body=client["pet"],
            device_id=client["device_id"],
        ),
        200,
        f"{client['username']} create pet",
    )
    visit = require(
        request(
            server.base_url,
            f"/api/pets/{pet['id']}/visits",
            method="POST",
            token=token,
            body={
                "chief_complaint": "Synthetic LAN acceptance visit",
                "history": "Synthetic test data only",
            },
            device_id=client["device_id"],
        ),
        200,
        f"{client['username']} create visit",
    )
    require(
        request(
            server.base_url,
            f"/api/visits/{visit['id']}/vitals",
            method="POST",
            token=token,
            body={
                "weight_kg": 8.5,
                "temperature_c": 38.4,
                "heart_rate_bpm": 100,
                "respiratory_rate_min": 24,
                "notes": "Synthetic CI measurement",
            },
            device_id=client["device_id"],
        ),
        200,
        f"{client['username']} create vitals",
    )
    require(
        request(
            server.base_url,
            f"/api/visits/{visit['id']}/diagnoses",
            method="POST",
            token=token,
            body={
                "name": "Synthetic CI diagnosis label",
                "status": "differential",
                "notes": "Not a real patient record or clinical recommendation",
            },
            device_id=client["device_id"],
        ),
        200,
        f"{client['username']} create diagnosis",
    )
    return {
        "owner_id": int(owner["id"]),
        "pet_id": int(pet["id"]),
        "visit_id": int(visit["id"]),
    }


def main() -> int:
    database_url = os.environ.get("VETMED_SHARED_DB_URL", "").strip()
    if not database_url:
        raise RuntimeError("VETMED_SHARED_DB_URL must point to the dedicated shared-clinic CI PostgreSQL 17 service")

    work_dir = Path(tempfile.mkdtemp(prefix="vetmed-shared-clinic-"))
    port = reserve_port()
    server = ApiServer(port=port, database_url=database_url, work_dir=work_dir)
    try:
        env = server.environment()
        prepare_database(database_url, env)
        server.start()
        print("[PASS] One clinic API server is ready against one shared PostgreSQL 17 database")

        admin_token = require(
            request(
                server.base_url,
                "/api/bootstrap",
                method="POST",
                body={
                    "token": "",
                    "username": "clinic-admin",
                    "full_name": "Shared Clinic CI Administrator",
                    "password": ADMIN_PASSWORD,
                },
                origin=BOOTSTRAP_ORIGIN,
            ),
            200,
            "initial clinic administrator bootstrap",
        )["access_token"]
        assert admin_token

        admin_token = login(
            server.base_url,
            "clinic-admin",
            ADMIN_PASSWORD,
            "CI-CLINIC-ADMIN",
        )
        print("[PASS] Primary administrator provisioned and authenticated")

        for client in CLIENTS:
            create_staff(server, admin_token, client)
            print(f"[PASS] Administrator created isolated employee account: {client['username']}")

        client_tokens: dict[str, str] = {}
        for client in CLIENTS:
            client_tokens[client["username"]] = complete_first_login(server, client)
            print(f"[PASS] {client['username']}: forced password change and least-privilege access verified")

        records: dict[str, dict[str, int]] = {}
        # Each simulated desktop is an independent HTTP session/device. They
        # share one server/database but retain distinct staff identities.
        for client in CLIENTS:
            records[client["username"]] = create_clinic_records(
                server, client, client_tokens[client["username"]]
            )
            print(f"[PASS] {client['username']}: owner, pet, visit, vitals and diagnosis saved")

        # Two clients read concurrently from the same live clinic API.
        def read_owners(client: dict) -> list[dict]:
            result = require(
                request(
                    server.base_url,
                    "/api/owners",
                    token=client_tokens[client["username"]],
                    device_id=client["device_id"],
                ),
                200,
                f"shared owner listing from {client['username']}",
            )
            assert isinstance(result, list)
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            owner_lists = list(pool.map(read_owners, CLIENTS))
        for rows in owner_lists:
            names = {row["full_name"] for row in rows}
            assert {client["owner"]["full_name"] for client in CLIENTS}.issubset(names)
        print("[PASS] Two independent client sessions concurrently read the same shared clinic records")

        for client in CLIENTS:
            row = records[client["username"]]
            pet_detail = require(
                request(
                    server.base_url,
                    f"/api/pets/{row['pet_id']}",
                    token=client_tokens[client["username"]],
                ),
                200,
                f"pet detail after create for {client['username']}",
            )
            assert pet_detail["pet"]["owner_id"] == row["owner_id"]
            visits = require(
                request(
                    server.base_url,
                    f"/api/pets/{row['pet_id']}/visits",
                    token=client_tokens[client["username"]],
                ),
                200,
                f"visit history for {client['username']}",
            )
            assert len(visits) == 1 and visits[0]["id"] == row["visit_id"]
        print("[PASS] Each client can retrieve its persisted pet and clinical visit under its own permissions")

        audit = require(
            request(server.base_url, "/api/audit/events?limit=200", token=admin_token),
            200,
            "administrator audit feed",
        )
        actors = {event.get("actor_username") for event in audit}
        assert {client["username"] for client in CLIENTS}.issubset(actors)
        integrity = require(
            request(server.base_url, "/api/audit/verify", token=admin_token),
            200,
            "audit hash-chain verification",
        )
        assert integrity.get("valid") is True
        print("[PASS] Administrator audit identifies both employees and the audit hash-chain verifies")

        # Restart only the API process; PostgreSQL and its synthetic clinic data
        # remain intact, matching a server-process recovery scenario.
        server.stop()
        server.start()
        print("[PASS] Clinic API restarted against the same persistent PostgreSQL database")

        for client in CLIENTS:
            token = login(
                server.base_url,
                client["username"],
                client["new_password"],
                client["device_id"] + "-AFTER-RESTART",
            )
            row = records[client["username"]]
            require(
                request(
                    server.base_url,
                    f"/api/pets/{row['pet_id']}",
                    token=token,
                ),
                200,
                f"record recovery for {client['username']} after API restart",
            )
        print("[PASS] Both client accounts recovered their own clinic records after API restart")

        print(
            "[PASS] Shared clinic acceptance: 1 API server, 1 PostgreSQL 17 database, "
            "2 independent client sessions, permissions, medical records, audit and restart recovery"
        )
        return 0
    finally:
        server.stop()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[FAIL] shared clinic acceptance: {exc}", file=sys.stderr)
        raise
