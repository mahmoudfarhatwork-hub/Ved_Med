from __future__ import annotations
import asyncio
import base64
import hashlib
import json
import socket
from app import discovery as discovery_module
from app.discovery import DISCOVERY_PROTOCOL, ClinicDiscoveryProtocol, build_discovery_response

class FakeTransport:
    def __init__(self) -> None:
        self.sent: list[tuple[bytes, tuple[str, int]]] = []
    def sendto(self, data: bytes, address: tuple[str, int]) -> None:
        self.sent.append((data, address))

def _probe(nonce: str = "0123456789abcdef0123456789abcdef") -> bytes:
    return json.dumps({"protocol": DISCOVERY_PROTOCOL, "version": 1, "type": "probe", "nonce": nonce}).encode()

def test_discovery_response_echoes_nonce_and_contains_only_public_ca_material():
    certificate = b"synthetic-public-ca-der"
    body = build_discovery_response(_probe(), ca_certificate=certificate)
    assert body is not None
    response = json.loads(body)
    assert response["type"] == "response"
    assert response["nonce"] == "0123456789abcdef0123456789abcdef"
    assert response["hostname"] == "vetmed.local"
    assert response["api_port"] == 8765
    assert response["ca_sha256"] == hashlib.sha256(certificate).hexdigest().upper()
    assert base64.b64decode(response["ca_certificate"]) == certificate
    assert "private_key" not in response and "token" not in response

def test_discovery_protocol_replies_to_probe_sender():
    transport = FakeTransport()
    protocol = ClinicDiscoveryProtocol(b"public-ca")
    protocol.connection_made(transport)  # type: ignore[arg-type]
    protocol.datagram_received(_probe(), ("192.168.10.20", 40000))
    assert len(transport.sent) == 1
    body, address = transport.sent[0]
    assert address == ("192.168.10.20", 40000)
    assert json.loads(body)["nonce"] == "0123456789abcdef0123456789abcdef"

def test_discovery_ignores_invalid_or_oversized_probes():
    assert build_discovery_response(b"not-json", ca_certificate=b"ca") is None
    assert build_discovery_response(b"x" * 513, ca_certificate=b"ca") is None
    assert build_discovery_response(_probe("short"), ca_certificate=b"ca") is None
    assert build_discovery_response(_probe(), ca_certificate=b"") is None
    assert build_discovery_response(_probe(), ca_certificate=b"x" * 8193) is None
    assert build_discovery_response(_probe(), ca_certificate=b"ca", api_port=70000) is None
    invalid = json.dumps({"protocol":"wrong","version":1,"type":"probe","nonce":"0123456789abcdef0123456789abcdef"}).encode()
    assert build_discovery_response(invalid, ca_certificate=b"ca") is None



def test_public_ca_pem_loader_accepts_one_certificate_and_rejects_multiple(tmp_path):
    from app.discovery import _load_der_ca_certificate

    encoded = base64.b64encode(b"synthetic-ca-der").decode("ascii")
    pem = f"-----BEGIN CERTIFICATE-----\n{encoded}\n-----END CERTIFICATE-----\n"
    certificate_path = tmp_path / "root-ca.pem"
    certificate_path.write_text(pem, encoding="ascii")
    assert _load_der_ca_certificate(certificate_path) == b"synthetic-ca-der"

    certificate_path.write_text(pem + pem, encoding="ascii")
    import pytest
    with pytest.raises(ValueError, match="exactly one certificate"):
        _load_der_ca_certificate(certificate_path)


def test_server_migration_target_validation_checks_real_ca_certificate_and_nonce():
    from datetime import datetime, timedelta, timezone
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ed25519
    from cryptography.x509.oid import NameOID
    from app.server_migration_api import _validate_discovery_response

    private_key = ed25519.Ed25519PrivateKey.generate()
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Vet med test clinic CA")])
    now = datetime.now(timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(private_key.public_key())
        .serial_number(1)
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=30))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(private_key, algorithm=None)
    )
    certificate_der = certificate.public_bytes(serialization.Encoding.DER)
    nonce = "0123456789abcdef0123456789abcdef"
    response = build_discovery_response(_probe(nonce), ca_certificate=certificate_der)
    assert response is not None

    verified = _validate_discovery_response(response, nonce)
    assert verified is not None
    assert verified["hostname"] == "vetmed.local"
    assert verified["api_port"] == 8765
    assert verified["verification_code"] == verified["ca_sha256"][-16:]

    assert _validate_discovery_response(response, "f" * 32) is None
    tampered = json.loads(response)
    tampered["ca_sha256"] = "0" * 64
    assert _validate_discovery_response(json.dumps(tampered).encode("utf-8"), nonce) is None



def test_discovery_protocol_ignores_non_lan_source_addresses():
    transport = FakeTransport()
    protocol = ClinicDiscoveryProtocol(b"public-ca")
    protocol.connection_made(transport)  # type: ignore[arg-type]

    protocol.datagram_received(_probe(), ("8.8.8.8", 40000))
    protocol.datagram_received(_probe(), ("127.0.0.1", 40000))
    protocol.datagram_received(_probe(), ("169.254.1.5", 40000))

    assert transport.sent == []


def test_missing_discovery_ca_does_not_raise_or_block_api_startup(tmp_path):
    result = asyncio.run(
        discovery_module.start_clinic_discovery_listener(tmp_path / "missing-ca.pem")
    )
    assert result is None



def test_default_discovery_listener_binds_each_concrete_interface_not_wildcard(monkeypatch, tmp_path):
    monkeypatch.setattr(discovery_module, "_load_der_ca_certificate", lambda _path: b"public-ca")
    monkeypatch.setattr(
        discovery_module,
        "_local_ipv4_addresses",
        lambda: ["127.0.0.1", "127.0.0.2"],
    )

    # The listener deliberately rejects port 0; reserve a free real UDP port
    # first, then bind both concrete loopback interfaces to that same port.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]

    async def exercise_listener():
        listener = await discovery_module.start_clinic_discovery_listener(
            tmp_path / "ca.pem", port=port
        )
        assert listener is not None
        try:
            return {
                transport.get_extra_info("sockname")[0]
                for transport in listener._transports
            }
        finally:
            listener.close()
            # Let asyncio deliver connection_lost before asyncio.run closes
            # the event loop that owns the UDP transports.
            await asyncio.sleep(0)

    bound_addresses = asyncio.run(exercise_listener())
    assert bound_addresses == {"127.0.0.1", "127.0.0.2"}
    assert "0.0.0.0" not in bound_addresses


def test_default_discovery_listener_disables_itself_without_private_interfaces(monkeypatch, tmp_path):
    monkeypatch.setattr(discovery_module, "_load_der_ca_certificate", lambda _path: b"public-ca")
    monkeypatch.setattr(discovery_module, "_local_ipv4_addresses", lambda: [])

    result = asyncio.run(
        discovery_module.start_clinic_discovery_listener(tmp_path / "ca.pem")
    )
    assert result is None

def test_discovery_rejects_invalid_non_private_and_non_ipv4_bind_addresses(monkeypatch, tmp_path):
    monkeypatch.setattr(discovery_module, "_load_der_ca_certificate", lambda _path: b"public-ca")

    for host in (
        "999.999.999.999",
        "0.0.0.0",
        "8.8.8.8",
        "127.0.0.1",
        "169.254.1.10",
        "224.0.0.1",
        "::1",
    ):
        result = asyncio.run(
            discovery_module.start_clinic_discovery_listener(tmp_path / "ca.pem", host=host)
        )
        assert result is None
