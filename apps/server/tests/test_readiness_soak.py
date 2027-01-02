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
