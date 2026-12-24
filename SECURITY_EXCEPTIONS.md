# Temporary security exception: Pillow CVE-2026-137940

**Status:** narrowly scoped, temporary exception  
**Reviewed:** 2026-12-24  
**Affected dependency:** Pillow 13.0.0  
**Exception ID:** CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9

## Advisory status

The GitHub-reviewed advisory states that versions through 13.0.0 are affected and, as of this review, lists no patched release. The upstream correction was merged in Pillow PR [#10641](https://github.com/python-pillow/Pillow/pull/10641), commit [f1d7ae17507a9131ee5f7599dd045a6ef4d40e08](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08), but a merged source change is not the same as a published, audited wheel. Pillow's release tracker lists 13.1.0 for January 2, 2027; that date is a plan, not an available fixed release as of this review.

The issue is specific to ImageMath integer division/modulo when an application invokes those operations with a signed 32-bit minimum value and a divisor of -1. It is not a general failure of every Pillow image-open operation.

## Vet_Med exposure assessment

The server uses Pillow only in `apps/server/app/main.py::_validate_profile_image` to validate and normalize profile photos. The server imports `PIL.Image` and `PIL.ImageOps`; it does not import or call `PIL.ImageMath`.

The upload path is limited to JPG, JPEG, PNG, and WebP; it checks the detected image format against the filename extension, limits the input to 5 MiB and 30 million pixels, applies EXIF orientation, and converts/saves the supported formats. TIFF is not an accepted format. The format check now occurs immediately after opening the image header and before `verify()`, orientation handling, conversion, or saving.

Regression coverage in `apps/server/tests/test_dependency_security.py` enforces two conditions:
1. No server application source file imports or references `ImageMath`.
2. A signed 32-bit TIFF payload disguised as a PNG is rejected with HTTP 415 before the image-verification/transform path.

These controls make the specific ImageMath operation described by this advisory unreachable through the current Vet_Med server API. They do not make Pillow 13.0.0 patched, and they must not be treated as permission to add ImageMath use later.

## CI handling

The Python dependency audit ignores **only** CVE-2026-137940, and only after running the regression tests above. All other vulnerabilities remain fatal to the audit job and V1 release gate. The exception must be removed when an official Pillow release containing the upstream fix is available and verified by the dependency audit and the image-upload tests.

The CI handling section uses a strict expiry guard against official PyPI metadata: once Pillow 13.1.0 or newer is published, CI fails until the team reviews the upstream fix, upgrades Pillow, and removes this exact ignore. A PyPI release is a review trigger, not automatic proof that the patch is correct.

Do not broaden the ignore to all Pillow findings, all CVEs, or the entire dependency audit.
