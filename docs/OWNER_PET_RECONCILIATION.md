# Owner and pet duplicate reconciliation

## Principles

Duplicate detection is a review aid, not an automatic merge mechanism. Candidate pairs are produced from normalized owner phone numbers or email addresses, and from normalized pet microchips or matching pet name/species/date-of-birth values under the same owner. A matching name alone is never sufficient.

## Review and merge

A reviewer selects the source record and the record that will remain, then previews the number of linked records that will move. A merge requires a reason and explicit confirmation.

Owner merges reassign active pets and eligible profile-photo links. Historical invoices remain attached to the source owner so the invoice's original ownership is preserved. If the surviving owner already has a profile photo, the source photo remains on the archived source.

Pet merges are allowed only when both pets have the same owner. Visit, vaccination, follow-up, hospitalization, attachment and eligible profile-photo relationships are reassigned. The source pet remains archived; its identifying fields and medical-history field are not overwritten or combined automatically. Authorized users with `medical_history.view` can inspect the source medical history from the merge detail screen.

## Audit and reversal

Each merge, reassigned relationship and reversal has an append-only ledger entry. The source record is archived, not deleted. Every moved relationship records its table key, record ID and original/target entity IDs. Reversal restores a relationship only when it still points to the expected target. If a relationship has changed since the merge, reversal stops and does not overwrite the newer relationship.

Requests use idempotency keys and request fingerprints to prevent duplicate merges or reversals. The operation is transactional and emits an audit event. The PostgreSQL and SQLite migrations install append-only protections for the merge, move and reversal ledgers. Downgrade is refused once ledger history exists.

## Permissions

- Candidate discovery and preview require the corresponding owner/pet view permissions.
- Owner merge and reversal require both `owners.manage` and `pets.manage`.
- Pet merge and reversal require `pets.manage`.
- Archived source medical history is returned only to administrators or users with `medical_history.view`.
