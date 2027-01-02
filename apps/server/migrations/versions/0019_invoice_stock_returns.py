"""Add immutable invoice stock-return and void ledgers.

Revision ID: 0019_invoice_stock_returns
Revises: 0018_user_profile_details
"""
from alembic import op
import sqlalchemy as sa


revision = "0019_invoice_stock_returns"
down_revision = "0018_user_profile_details"
branch_labels = None
depends_on = None

_STOCK_SOURCE_CHECK = (
    "source_type IN ('receipt', 'prescription', 'vaccination', 'adjustment', "
    "'invoice', 'invoice_return')"
)


def _check_sql(bind, table_name: str, constraint_name: str) -> str | None:
    for item in sa.inspect(bind).get_check_constraints(table_name):
        if item.get("name") == constraint_name:
            return item.get("sqltext", "")
    return None


def _create_sqlite_append_only_triggers(bind, table: str, prefix: str) -> None:
    bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {prefix}_no_update")
    bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {prefix}_no_delete")
    bind.exec_driver_sql(
        f"CREATE TRIGGER {prefix}_no_update BEFORE UPDATE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{table} are append-only'); END"
    )
    bind.exec_driver_sql(
        f"CREATE TRIGGER {prefix}_no_delete BEFORE DELETE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{table} are append-only'); END"
    )


def upgrade():
    bind = op.get_bind()

    op.create_table(
        "invoice_stock_returns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("return_code", sa.String(length=24), nullable=False),
        sa.Column("invoice_id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("request_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("return_code", name="uq_invoice_stock_returns_return_code"),
        sa.UniqueConstraint("idempotency_key", name="uq_invoice_stock_returns_idempotency_key"),
        sa.CheckConstraint("action IN ('return', 'void')", name="ck_invoice_stock_returns_action"),
    )
    op.create_index("ix_invoice_stock_returns_invoice_id", "invoice_stock_returns", ["invoice_id"])
    op.create_index(
        "ix_invoice_stock_returns_invoice_created",
        "invoice_stock_returns",
        ["invoice_id", "created_at"],
    )

    op.create_table(
        "invoice_stock_return_lines",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("return_id", sa.Integer(), nullable=False),
        sa.Column("invoice_item_id", sa.Integer(), nullable=False),
        sa.Column("inventory_item_id", sa.Integer(), nullable=False),
        sa.Column("batch_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=False),
        sa.Column("disposition", sa.String(length=12), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["return_id"], ["invoice_stock_returns.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["invoice_item_id"], ["invoice_items.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["inventory_item_id"], ["inventory_items.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["batch_id"], ["inventory_batches.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint(
            "return_id", "invoice_item_id", "batch_id",
            name="uq_invoice_stock_return_line_source_batch",
        ),
        sa.CheckConstraint("quantity > 0", name="ck_invoice_stock_return_line_quantity_positive"),
        sa.CheckConstraint(
            "disposition IN ('restock', 'quarantine', 'discard')",
            name="ck_invoice_stock_return_line_disposition",
        ),
    )
    for index_name, column_name in (
        ("ix_invoice_stock_return_lines_return_id", "return_id"),
        ("ix_invoice_stock_return_lines_invoice_item_id", "invoice_item_id"),
        ("ix_invoice_stock_return_lines_inventory_item_id", "inventory_item_id"),
        ("ix_invoice_stock_return_lines_batch_id", "batch_id"),
    ):
        op.create_index(index_name, "invoice_stock_return_lines", [column_name])

    stock_check = _check_sql(bind, "stock_movements", "ck_stock_movement_source_type")
    if stock_check is None or "'invoice_return'" not in stock_check:
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("stock_movements", recreate="always") as batch:
                if stock_check is not None:
                    batch.drop_constraint("ck_stock_movement_source_type", type_="check")
                batch.create_check_constraint("ck_stock_movement_source_type", _STOCK_SOURCE_CHECK)
            _create_sqlite_append_only_triggers(bind, "stock_movements", "stock_movements")
        elif bind.dialect.name == "postgresql":
            if stock_check is not None:
                op.drop_constraint("ck_stock_movement_source_type", "stock_movements", type_="check")
            op.create_check_constraint(
                "ck_stock_movement_source_type", "stock_movements", _STOCK_SOURCE_CHECK
            )

    if bind.dialect.name == "sqlite":
        _create_sqlite_append_only_triggers(bind, "invoice_stock_returns", "invoice_stock_returns")
        _create_sqlite_append_only_triggers(
            bind, "invoice_stock_return_lines", "invoice_stock_return_lines"
        )
    elif bind.dialect.name == "postgresql":
        bind.exec_driver_sql(
            "CREATE FUNCTION vetmed_reject_invoice_stock_return_mutation() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN "
            "RAISE EXCEPTION 'invoice stock return records are append-only'; "
            "RETURN OLD; END; $$"
        )
        bind.exec_driver_sql(
            "CREATE TRIGGER invoice_stock_returns_append_only "
            "BEFORE UPDATE OR DELETE ON invoice_stock_returns "
            "FOR EACH ROW EXECUTE FUNCTION vetmed_reject_invoice_stock_return_mutation()"
        )
        bind.exec_driver_sql(
            "CREATE TRIGGER invoice_stock_return_lines_append_only "
            "BEFORE UPDATE OR DELETE ON invoice_stock_return_lines "
            "FOR EACH ROW EXECUTE FUNCTION vetmed_reject_invoice_stock_return_mutation()"
        )


def downgrade():
    bind = op.get_bind()
    return_count = bind.exec_driver_sql(
        "SELECT COUNT(*) FROM invoice_stock_returns"
    ).scalar_one()
    if return_count:
        raise RuntimeError(
            "Cannot downgrade invoice stock returns while return or void ledger records exist"
        )

    if bind.dialect.name == "sqlite":
        for prefix in (
            "invoice_stock_returns",
            "invoice_stock_return_lines",
        ):
            bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {prefix}_no_update")
            bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {prefix}_no_delete")
    elif bind.dialect.name == "postgresql":
        bind.exec_driver_sql(
            "DROP TRIGGER IF EXISTS invoice_stock_returns_append_only ON invoice_stock_returns"
        )
        bind.exec_driver_sql(
            "DROP TRIGGER IF EXISTS invoice_stock_return_lines_append_only ON invoice_stock_return_lines"
        )
        bind.exec_driver_sql(
            "DROP FUNCTION IF EXISTS vetmed_reject_invoice_stock_return_mutation()"
        )

    for index_name, table_name in (
        ("ix_invoice_stock_return_lines_batch_id", "invoice_stock_return_lines"),
        ("ix_invoice_stock_return_lines_inventory_item_id", "invoice_stock_return_lines"),
        ("ix_invoice_stock_return_lines_invoice_item_id", "invoice_stock_return_lines"),
        ("ix_invoice_stock_return_lines_return_id", "invoice_stock_return_lines"),
    ):
        op.drop_index(index_name, table_name=table_name)
    op.drop_table("invoice_stock_return_lines")
    op.drop_index("ix_invoice_stock_returns_invoice_created", table_name="invoice_stock_returns")
    op.drop_index("ix_invoice_stock_returns_invoice_id", table_name="invoice_stock_returns")
    op.drop_table("invoice_stock_returns")

    if bind.dialect.name == "sqlite":
        with op.batch_alter_table("stock_movements", recreate="always") as batch:
            batch.drop_constraint("ck_stock_movement_source_type", type_="check")
            batch.create_check_constraint(
                "ck_stock_movement_source_type",
                "source_type IN ('receipt', 'prescription', 'vaccination', 'adjustment', 'invoice')",
            )
        _create_sqlite_append_only_triggers(bind, "stock_movements", "stock_movements")
    elif bind.dialect.name == "postgresql":
        op.drop_constraint("ck_stock_movement_source_type", "stock_movements", type_="check")
        op.create_check_constraint(
            "ck_stock_movement_source_type",
            "stock_movements",
            "source_type IN ('receipt', 'prescription', 'vaccination', 'adjustment', 'invoice')",
        )
