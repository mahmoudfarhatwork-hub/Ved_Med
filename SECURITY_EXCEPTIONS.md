# Temporary security exception: Pillow CVE-2026-137940

**Status:** narrowly scoped, temporary exception  
**Reviewed:** 2026-12-28  
**Affected dependency:** Pillow 13.0.0  
**Exception ID:** CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9

## Advisory status

Rechecked on 28 December 2026: versions through Pillow 13.0.0 remain affected and no patched stable release is listed. Pillow's official release notes still mark 13.1.0 as **unreleased**; Pillow's release schedule lists January 2, 2027 as the planned next quarterly release, not as an available fix. The upstream correction was merged in Pillow PR [#10641](https://github.com/python-pillow/Pillow/pull/10641), commit [f1d7ae17507a9131ee5f7599dd045a6ef4d40e08](https://github.com/python-pillow/Pillow/commit/f1d7ae17507a9131ee5f7599dd045a6ef4d40e08), but a merged source change is not the same as a published, audited wheel. Sources: [Pillow release notes](https://pillow.readthedocs.io/en/latest/releasenotes/) and [CVE-2026-137940 advisory](https://access.redhat.com/security/cve/cve-2026-137940).

The issue is specific to ImageMath integer division/modulo when an application invokes those operations with a signed 32-bit minimum value and a divisor of -1. It is not a general failure of every Pillow image-open operation.

## Vet_Med exposure assessment

The server uses Pillow only in `apps/server/app/main.py::_validate_profile_image` to validate and normalize profile photos. The server imports `PIL.Image` and `PIL.ImageOps`; it does not import or call `PIL.ImageMath`.

The upload path is limited to JPG, JPEG, PNG, and WebP; it checks the detected image format against the filename extension, limits the input to 5 MiB and 30 million pixels, applies EXIF orientation, and converts/saves the supported formats. TIFF is not an accepted format. The format check now occurs immediately after opening the image header and before `verify()`, orientation handling, conversion, or saving.

Regression coverage in `apps/server/tests/test_dependency_security.py` enforces two conditions:
1. No server application source file imports or references `ImageMath`.
2. A signed 32-bit TIFF payload disguised as a PNG is rejected with HTTP 415 before the image-verification/transform path.

These controls make the specific ImageMath operation described by this advisory unreachable through the current Vet_Med server API. The current exact-head acceptance workflow also runs the dedicated dependency-security regression tests; the scoped advisory ignore remains active only while those tests and the strict release-expiry guard pass. They do not make Pillow 13.0.0 patched, and they must not be treated as permission to add ImageMath use later.

## CI handling

The Python dependency audit ignores **only** CVE-2026-137940, and only after running the regression tests above. All other vulnerabilities remain fatal to the audit job and V1 release gate. The exception must be removed when an official Pillow release containing the upstream fix is available and verified by the dependency audit and the image-upload tests.

The CI handling section uses a strict expiry guard against official PyPI metadata: once Pillow 13.1.0 or newer is published, CI fails until the team reviews the upstream fix, upgrades Pillow, and removes this exact ignore. A PyPI release is a review trigger, not automatic proof that the patch is correct.

Do not broaden the ignore to all Pillow findings, all CVEs, or the entire dependency audit.


## TLS cryptographic transition note

**Reviewed:** 2027-01-01  
**Current generated certificate profile:** P-384 (secp384r1) for both the clinic root CA and server leaf key.

P-256 leaf keys were replaced with P-384 after the current NIST transition guidance marked curves below 384 bits as deprecated for new protection. This is an interim classical-cryptography profile, not a post-quantum solution. NIST's current transition timeline also schedules P-384 and larger quantum-vulnerable public-key algorithms for deprecation after 2028-12-31, with broader disallowance planned after 2032-12-31. Track that timeline and plan a tested post-quantum or hybrid TLS migration rather than treating P-384 as permanent.

The root CA is preserved during ordinary server-leaf renewal, so joined clients do not need to re-trust a new CA merely because the leaf certificate is renewed. Existing installed P-256 leaf certificates are not silently replaced by this code change; they must be renewed through the supported certificate-renewal procedure. Validate the renewal on supported Windows versions and clinic clients before a production rollout.

Reference: [NIST Cryptographic Algorithm Transitions](https://csrc.nist.gov/projects/crypto-transitions/timelines), checked 2027-01-01.
