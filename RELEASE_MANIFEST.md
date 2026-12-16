# Vet med — Release manifest status

**Reviewed:** 16 December 2026

- Latest published Windows installer confirmed in the project documentation: v0.4.20.
- Source candidate: 0.4.21; it is not a published production release.
- Official release location: [veterinarydev-png/Ved_Med v0.4.20](https://github.com/veterinarydev-png/Ved_Med/releases/tag/v0.4.20).
- The current secondary repository mahmoudfarhatwork-hub/Ved_Med has historical Draft PR test assets only. No installer asset was found matching current main SHA 8c510d29026649b600f1e8b0235ffc21563dfb6d or current PR #4 head 1a4b9e579bfc01752b875e5c786be2ceb61a9f5b.
- Do not label an old Draft asset as the current release candidate.

A production release must be created only from a matching version tag after exact-head validation. The final installer, SHA-256 manifest, test report and source SHA must refer to the same release candidate. SHA-256 checks file integrity, not publisher identity.

**Signing:** the reviewed pipeline documentation states that Authenticode code signing is not currently enabled. Commercial release requires a trusted publisher signature and SmartScreen validation.

See BUILD_STATUS.md, MASTER_REQUIREMENTS_AR.md and docs/GITHUB_PR_AUDIT_AR.md for the current acceptance decision.