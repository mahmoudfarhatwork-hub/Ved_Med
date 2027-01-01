from __future__ import annotations

import json
import sys
import http.client
import ssl

from packaging.version import InvalidVersion, Version


PATCHED_RELEASE_THRESHOLD = Version("13.1.0")


def main() -> int:
    try:
        # The HTTPS client fixes both the host and request path; there is no URL
        # parser that can accept file:// or another caller-controlled scheme.
        tls_context = ssl.create_default_context()
        tls_context.check_hostname = True
        tls_context.verify_mode = ssl.CERT_REQUIRED
        connection = http.client.HTTPSConnection(  # nosemgrep: python.lang.security.audit.httpsconnection-detected.httpsconnection-detected -- fixed host and explicit certificate/hostname verification context.
            "pypi.org",
            timeout=15,
            context=tls_context,
        )
        try:
            connection.request(
                "GET",
                "/pypi/Pillow/json",
                headers={"User-Agent": "VetMed-Pillow-CVE-Exception-Expiry-Check/1.0"},
            )
            response = connection.getresponse()
            if response.status != 200:
                raise OSError(f"PyPI returned HTTP {response.status}: {response.reason}")
            metadata = json.load(response)
        finally:
            connection.close()
        latest_text = metadata["info"]["version"]
        latest = Version(latest_text)
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, InvalidVersion) as exc:
        print(
            "Unable to verify the temporary Pillow exception against official PyPI "
            f"metadata; failing closed: {exc}",
            file=sys.stderr,
        )
        return 2

    if latest >= PATCHED_RELEASE_THRESHOLD:
        print(
            f"Pillow {latest} is now published. Review the upstream fix, upgrade "
            "Pillow, remove --ignore-vuln CVE-2026-137940, and delete this "
            "temporary exception before accepting the build.",
            file=sys.stderr,
        )
        return 1

    print(
        f"Temporary Pillow exception remains time-bound: latest PyPI release is "
        f"{latest}; expiry threshold is {PATCHED_RELEASE_THRESHOLD}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
