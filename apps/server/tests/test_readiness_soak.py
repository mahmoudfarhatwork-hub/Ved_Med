from __future__ import annotations

import time

from app import main


def test_readiness_endpoint_remains_healthy_during_sustained_requests(client, monkeypatch, tmp_path):
    # Keep all writes inside pytest's temporary directory; never touch a real clinic data folder.
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "clinic-data")
    deadline = time.monotonic() + 30.0
    latencies: list[float] = []
    while time.monotonic() < deadline:
        started = time.monotonic()
        response = client.get("/health/ready")
        latencies.append(time.monotonic() - started)
        assert response.status_code == 200, response.text
        payload = response.json()
        assert payload["status"] == "ready"
        assert payload["database"] == "reachable"
        assert payload["storage"] == "writable"

    assert len(latencies) >= 100, f"Only {len(latencies)} successful readiness requests completed."
    latencies.sort()
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))]
    print(
        f"30-second readiness soak: {len(latencies)} requests; "
        f"p95={p95 * 1000:.1f} ms; max={latencies[-1] * 1000:.1f} ms"
    )


def test_health_diagnostics_reports_database_storage_and_backup_status(client, monkeypatch, tmp_path):
    uploads = tmp_path / "clinic-data" / "uploads"
    uploads.mkdir(parents=True)
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "clinic-data")
    monkeypatch.setattr(main, "BACKUP_DIR_CONFIGURED", False)

    response = client.get("/health/diagnostics")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["service"] == "vetmed-api"
    assert payload["database"] == "reachable"
    assert payload["schema"] == "not_checked"
    assert payload["storage"] == "writable"
    assert payload["backup_destination"] == "not_configured"
    assert payload["checked_at"]


def test_health_diagnostics_keeps_api_online_and_reports_database_failure(client, monkeypatch, tmp_path):
    uploads = tmp_path / "clinic-data" / "uploads"
    uploads.mkdir(parents=True)
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "clinic-data")
    monkeypatch.setattr(main, "BACKUP_DIR_CONFIGURED", False)

    def broken_session_factory():
        raise RuntimeError("private database connection detail")

    monkeypatch.setattr(main.app.state, "test_session_factory", broken_session_factory, raising=False)

    response = client.get("/health/diagnostics")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"] == "unavailable"
    assert payload["schema"] == "unknown"
    assert payload["storage"] == "writable"
    assert "private database connection detail" not in response.text
