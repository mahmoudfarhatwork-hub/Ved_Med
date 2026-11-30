from __future__ import annotations

from scripts.adopt_supabase_schema import blocking_schema_diffs


def test_cloud_schema_adoption_allows_only_extra_indexes():
    diffs = [
        ("remove_index", "existing_extra_index"),
        ("add_index", "required_application_index"),
        ("modify_nullable", "public", "users", "is_admin", True, False),
    ]
    assert blocking_schema_diffs(diffs) == diffs[1:]



def test_cloud_schema_adoption_excludes_only_0014_objects_for_0013_baseline():
    from sqlalchemy import Column, Integer, MetaData, String, Table, UniqueConstraint, Index
    from scripts.adopt_supabase_schema import include_baseline_0013_object

    invoices = Table(
        "invoices", MetaData(),
        Column("id", Integer, primary_key=True),
        Column("idempotency_key", String(64), unique=True),
        Column("request_fingerprint", String(64)),
    )
    assert include_baseline_0013_object(
        invoices.c.idempotency_key, "idempotency_key", "column", False, None
    ) is False
    assert include_baseline_0013_object(
        invoices.c.request_fingerprint, "request_fingerprint", "column", False, None
    ) is False
    assert include_baseline_0013_object(
        invoices.c.id, "id", "column", False, None
    ) is True

    invoice_items = Table(
        "invoice_items", MetaData(),
        Column("inventory_item_id", Integer),
        Column("unit_conversion_id", Integer),
    )
    invoice_index = Index("ix_invoice_items_inventory_item_id", invoice_items.c.inventory_item_id)
    assert include_baseline_0013_object(
        invoice_index, invoice_index.name, "index", False, None
    ) is False
    from sqlalchemy import ForeignKeyConstraint
    inventory_fk = ForeignKeyConstraint(
        [invoice_items.c.inventory_item_id], ["inventory_items.id"]
    )
    assert include_baseline_0013_object(
        inventory_fk, inventory_fk.name, "foreign_key_constraint", True, None
    ) is False
