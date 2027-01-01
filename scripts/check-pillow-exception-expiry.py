from __future__ import annotations

import json
import sys
from urllib.request import Request, urlopen

from packaging.version import InvalidVersion, Version


PYPI_JSON = "https://pypi.org/pypi/Pillow/json"
PATCHED_RELEASE_THRESHOLD = Version("13.1.0")


def main() -> int:
    request = Request(
        PYPI_JSON,
        headers={"User-Agent": "VetMed-Pillow-CVE-Exception-Expiry-Check/1.0"},
    )
    try:
        # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected -- request URL is the fixed module constant PYPI_JSON; no user-controlled value can select a scheme or path.
        with urlopen(request, timeout=15) as response:
            metadata = json.load(response)
        latest_text = metadata["info"]["version"]
        latest = Version(latest_text)
    except (OSError, ValueError, KeyError, TypeError, InvalidVersion) as exc:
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
