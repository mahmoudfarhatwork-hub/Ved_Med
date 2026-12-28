from __future__ import annotations
import asyncio
import base64
import ipaddress
import hashlib
import json
import logging
import re
import socket
from pathlib import Path

logger = logging.getLogger(__name__)
DISCOVERY_PROTOCOL = "vetmed-clinic-discovery"
DISCOVERY_PORT = 8766
API_PORT = 8765
MAX_PROBE_BYTES = 512
MAX_CA_CERTIFICATE_BYTES = 8192
MAX_RESPONSE_BYTES = 16384
_NONCE_PATTERN = re.compile(r"^[0-9a-f]{32}$")


def _is_allowed_lan_peer(address: str) -> bool:
    """Accept discovery probes only from private, routable IPv4 peers."""
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return False
    return (
        parsed.version == 4
        and parsed.is_private
        and not parsed.is_loopback
        and not parsed.is_link_local
        and not parsed.is_unspecified
    )


def _load_der_ca_certificate(pem_path: Path) -> bytes:
    pem = pem_path.read_bytes()
    blocks = re.findall(rb"-----BEGIN CERTIFICATE-----\s*(.*?)\s*-----END CERTIFICATE-----", pem, flags=re.DOTALL)
    if len(blocks) != 1:
        raise ValueError("The clinic root CA PEM must contain exactly one certificate.")
    encoded = re.sub(rb"\s+", b"", blocks[0])
    certificate = base64.b64decode(encoded, validate=True)
    if not certificate or len(certificate) > MAX_CA_CERTIFICATE_BYTES:
        raise ValueError("The clinic root CA certificate has an unsupported size.")
    return certificate


def build_discovery_response(datagram: bytes, *, ca_certificate: bytes, api_port: int = API_PORT) -> bytes | None:
    """Return public, non-secret clinic join metadata for a valid nonce-bound probe."""
    if not isinstance(datagram, bytes) or not datagram or len(datagram) > MAX_PROBE_BYTES:
        return None
    if not ca_certificate or len(ca_certificate) > MAX_CA_CERTIFICATE_BYTES:
        return None
    if type(api_port) is not int or not 1 <= api_port <= 65535:
        return None
    try:
        request = json.loads(datagram.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(request, dict):
        return None
    if request.get("protocol") != DISCOVERY_PROTOCOL or request.get("version") != 1 or request.get("type") != "probe":
        return None
    nonce = request.get("nonce")
    if not isinstance(nonce, str) or not _NONCE_PATTERN.fullmatch(nonce):
        return None
    response = {
        "protocol": DISCOVERY_PROTOCOL, "version": 1, "type": "response", "nonce": nonce,
        "hostname": "vetmed.local", "api_port": api_port,
        "ca_sha256": hashlib.sha256(ca_certificate).hexdigest().upper(),
        "ca_certificate": base64.b64encode(ca_certificate).decode("ascii"),
    }
    encoded = json.dumps(response, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return encoded if len(encoded) <= MAX_RESPONSE_BYTES else None


class ClinicDiscoveryProtocol(asyncio.DatagramProtocol):
    def __init__(self, ca_certificate: bytes, api_port: int = API_PORT) -> None:
        self._ca_certificate = ca_certificate
        self._api_port = api_port
        self._transport: asyncio.DatagramTransport | None = None

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self._transport = transport  # type: ignore[assignment]

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        if not _is_allowed_lan_peer(addr[0]):
            return
        response = build_discovery_response(data, ca_certificate=self._ca_certificate, api_port=self._api_port)
        if response is not None and self._transport is not None:
            self._transport.sendto(response, addr)

    def error_received(self, exc: OSError) -> None:
        logger.debug("Clinic discovery UDP error: %s", exc)


async def start_clinic_discovery_listener(
    certificate_path: Path, *, host: str = "0.0.0.0", port: int = DISCOVERY_PORT
) -> asyncio.DatagramTransport | None:
    """Start optional LAN discovery; API startup must not depend on UDP availability."""
    try:
        ca_certificate = _load_der_ca_certificate(certificate_path)
    except (OSError, ValueError) as exc:
        logger.warning("LAN discovery is disabled because its public CA certificate is unavailable: %s", exc)
        return None
    if not 1 <= port <= 65535:
        logger.warning("LAN discovery is disabled because UDP port %s is invalid.", port)
        return None
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Wildcard binding is required to receive subnet/global UDP broadcasts.
        # The Windows installer restricts UDP/%s to the selected Private adapter and LocalSubnet.
        sock.bind((host, port))
        sock.setblocking(False)
        loop = asyncio.get_running_loop()
        transport, _ = await loop.create_datagram_endpoint(lambda: ClinicDiscoveryProtocol(ca_certificate), sock=sock)
        logger.info("Vet med LAN discovery is listening on UDP/%s", port)
        return transport
    except OSError as exc:
        sock.close()
        logger.warning("LAN discovery is disabled because UDP/%s could not be bound: %s", port, exc)
        return None
