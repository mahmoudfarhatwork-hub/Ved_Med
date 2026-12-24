from __future__ import annotations

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from PIL import Image

from app.main import _validate_profile_image


APP_SOURCE = Path(__file__).resolve().parents[1] / "app"


def test_server_application_does_not_import_or_reference_pillow_imagemath() -> None:
    """CVE-2026-137940 is reachable only through ImageMath integer div/mod operations."""
    references: list[str] = []
    for source_path in sorted(APP_SOURCE.rglob("*.py")):
        source = source_path.read_text(encoding="utf-8")
        if "ImageMath" in source:
            references.append(str(source_path.relative_to(APP_SOURCE)))
    assert references == [], (
        "Do not add Pillow ImageMath to the server request path without first "
        "removing the CVE-2026-137940 exception and upgrading to a patched release. "
        f"References found in: {references}"
    )


def test_profile_photo_rejects_tiff_payload_before_image_verification() -> None:
    """The upload API accepts JPG/PNG/WebP only; a TIFF cannot reach later transforms."""
    stream = BytesIO()
    Image.new("I", (1, 1), -(2**31)).save(stream, format="TIFF")

    upload = SimpleNamespace(
        filename="profile.png",
        content_type="image/png",
    )
    with pytest.raises(HTTPException) as error:
        _validate_profile_image(upload, stream.getvalue())

    assert error.value.status_code == 415
    assert "bytes do not match" in str(error.value.detail).lower()
