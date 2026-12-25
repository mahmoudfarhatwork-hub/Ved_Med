from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import ipaddress
import json
import secrets
import socket
import ssl
import sys
from http.client import HTTPSConnection
from pathlib import Path
from typing import NoReturn

from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding

DISCOVERY_PORT = 8766
API_PORT = 8765
MAX_ARCHIVE_BYTES = 20 * 1024 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024


def fail(message: str) -> NoReturn:
    print(f"[FAILED] {message}", file=sys.stderr)
    raise SystemExit(1)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_target(target_ip: str, expected_pin: str) -> tuple[bytes, ssl.SSLContext]:
    nonce = secrets.token_hex(16)
    probe = json.dumps({
        "protocol": "vetmed-clinic-discovery",
        "version": 1,
        "type": "probe",
        "nonce": nonce,
    }, separators=(",", ":")).encode("ascii")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(6)
        sock.sendto(probe, (target_ip, DISCOVERY_PORT))
        try:
            response_bytes, peer = sock.recvfrom(16384)
        except TimeoutError:
            fail("No Vet med server answered discovery on UDP/8766. Check both PCs are on the same Private LAN.")
    if peer[0] != target_ip:
        fail("The discovery response came from a different IP address.")
    try:
        response = json.loads(response_bytes.decode("utf-8"))
    except Exception:
        fail("The target returned invalid discovery metadata.")
    if (
        response.get("protocol") != "vetmed-clinic-discovery"
        or response.get("version") != 1
        or response.get("type") != "response"
        or response.get("nonce") != nonce
        or response.get("hostname") != "vetmed.local"
        or response.get("api_port") != API_PORT
    ):
        fail("The target discovery response did not match the requested clinic protocol.")

    try:
        certificate_der = base64.b64decode(response["ca_certificate"], validate=True)
        certificate = x509.load_der_x509_certificate(certificate_der)
        constraints = certificate.extensions.get_extension_for_class(x509.BasicConstraints).value
        if not constraints.ca:
            fail("The discovered TLS certificate is not a certificate authority.")
        calculated = hashlib.sha256(certificate_der).hexdigest().upper()
        advertised = str(response["ca_sha256"]).upper()
    except SystemExit:
        raise
    except Exception:
        fail("The target certificate is missing or invalid.")
    if calculated != advertised:
        fail("The discovery certificate fingerprint did not match its advertised SHA-256.")
    actual_pin = calculated[-16:]
    if actual_pin != expected_pin.strip().upper():
        fail("The certificate verification code does not match the code displayed on the target PC.")
    pem = certificate.public_bytes(Encoding.PEM).decode("ascii")
    context = ssl.create_default_context(cadata=pem)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return certificate_der, context


class PinnedTargetConnection(HTTPSConnection):
    def __init__(self, target_ip: str, context: ssl.SSLContext):
        super().__init__("vetmed.local", port=API_PORT, timeout=30, context=context)
        self.target_ip = target_ip

    def connect(self):
        raw_socket = socket.create_connection((self.target_ip, self.port), self.timeout)
        self.sock = self._context.wrap_socket(raw_socket, server_hostname=self.host)


def send_backup(backup: Path, target_ip: str) -> None:
    address = ipaddress.ip_address(target_ip)
    if address.version != 4 or not address.is_private or address.is_loopback or address.is_link_local:
        fail("Target IP must be a private IPv4 address on the clinic LAN.")
    if not backup.is_file() or backup.is_symlink():
        fail("Select an existing regular encrypted .vmbak file.")
    if backup.suffix.lower() != ".vmbak":
        fail("Only Vet med .vmbak encrypted backup files are accepted.")
    size = backup.stat().st_size
    if size < 1 or size > MAX_ARCHIVE_BYTES:
        fail("Backup is empty or exceeds the 20 GiB transfer limit.")

    print("Enter the 16-character CA verification code shown on the target PC.")
    pin = input("Target CA code: ").strip().upper()
    if len(pin) != 16 or any(char not in "0123456789ABCDEF" for char in pin):
        fail("CA verification code must be exactly 16 hexadecimal characters.")
    token = getpass.getpass("One-time migration receiver token: ").strip()
    if len(token) < 32 or "\r" in token or "\n" in token:
        fail("Migration receiver token is invalid.")
    passphrase = getpass.getpass("Encrypted backup passphrase: ")
    if len(passphrase) < 16 or len(passphrase) > 256 or not passphrase.strip():
        fail("Backup passphrase must contain 16 to 256 non-blank characters.")

    digest = sha256_file(backup)
    _, context = discover_target(str(address), pin)
    connection = PinnedTargetConnection(str(address), context)
    encoded_passphrase = base64.b64encode(passphrase.encode("utf-8")).decode("ascii")
    try:
        connection.putrequest("POST", "/api/server-migration/receive")
        connection.putheader("Content-Type", "application/octet-stream")
        connection.putheader("Content-Length", str(size))
        connection.putheader("X-VetMed-Migration-Token", token)
        connection.putheader("X-VetMed-Migration-SHA256", digest)
        connection.putheader("X-VetMed-Backup-Passphrase-B64", encoded_passphrase)
        connection.endheaders()
        print(f"Sending {backup.name} ({size:,} bytes) to {address}:{API_PORT} over verified HTTPS...")
        with backup.open("rb") as stream:
            sent = 0
            while True:
                chunk = stream.read(CHUNK_BYTES)
                if not chunk:
                    break
                connection.send(chunk)
                sent += len(chunk)
                percent = int(sent * 100 / size)
                print(f"\rTransfer: {percent:3d}% ({sent:,}/{size:,} bytes)", end="", flush=True)
        response = connection.getresponse()
        body_bytes = response.read(1024 * 1024)
        try:
            body = json.loads(body_bytes.decode("utf-8"))
        except Exception:
            fail(f"Target returned HTTP {response.status} with an invalid response.")
        print()
        if response.status != 201 or not body.get("accepted"):
            fail(f"Target rejected transfer (HTTP {response.status}): {body.get('detail', body)}")
        if body.get("sha256") != digest or body.get("status") != "verified_pending_offline_restore":
            fail("Target receipt did not match the local archive. Do not proceed with cutover.")
        print("[VERIFIED] Transfer arrived and passed target-side checksum, decryption and manifest validation.")
        print(f"Target pending file: {body.get('filename')}")
        print("The target has NOT restored the database. Complete the offline restore on the target PC before reconnecting clients.")
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Transfer a Vet med encrypted migration backup to a verified target clinic server.")
    parser.add_argument("--backup", required=True, type=Path, help="Encrypted .vmbak file created from the source clinic.")
    parser.add_argument("--target-ip", required=True, help="Target server's private IPv4 address.")
    args = parser.parse_args()
    try:
        send_backup(args.backup.expanduser().resolve(), args.target_ip.strip())
    except KeyboardInterrupt:
        fail("Transfer interrupted. The target will not apply an incomplete package.")


if __name__ == "__main__":
    main()
