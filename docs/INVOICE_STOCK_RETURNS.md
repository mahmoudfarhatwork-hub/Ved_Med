# Invoice stock returns and voids

## Physical returns are not cash refunds

The stock-return workflow is deliberately separate from invoice refunds. A physical return records what happened to the goods; a refund records money paid back to the customer. Neither action silently performs the other.

## Return eligibility

Every return line must reference an invoice item and the original FEFO batch allocated to that item. The sum of previous and new return quantities for that item/batch cannot exceed the original sold quantity. The invoice and its source inventory rows are locked while the operation is prepared and committed.

A return line must be assigned one disposition:

- `restock`: the quantity is added back to the original batch and an append-only inbound stock movement is recorded. The item must be active. Medication and vaccine batches must have a known, unexpired expiry date.
- `quarantine`: the return is recorded, but no saleable quantity is added.
- `discard`: the return is recorded as not saleable; no quantity is added.

Expired or undated medication/vaccine batches cannot be restocked. They must be quarantined or discarded.

## Invoice void

Voiding is available only for an unpaid invoice with no payment or refund history. Every stock-linked quantity must already have been returned or be accounted for in the void request. The chosen disposition is persisted for each physical quantity. A voided invoice cannot accept later payments or refunds.

## Audit and recovery

Return headers, return lines, and stock movements are append-only. Each create request carries an idempotency key and a request fingerprint so a retry cannot post the same physical return twice. The invoice detail response reports original, returned, and still-returnable quantities, along with the return history.

The migration downgrade intentionally refuses to remove return tables after any return/void ledger has been recorded.
## Migration dependency

This branch's Alembic revision `0019_invoice_stock_returns` follows the account/onboarding revision `0018_user_profile_details` from PR #18. The PostgreSQL acceptance and encrypted-backup restore gates include both revisions in their explicitly accepted schema-head set on the dependency branch. The PostgreSQL and encrypted-backup acceptance scripts explicitly recognize revision 0019 while keeping earlier accepted revisions unchanged.
