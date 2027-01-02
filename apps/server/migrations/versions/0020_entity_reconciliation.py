"""Add reversible owner/pet duplicate reconciliation ledgers.

Revision ID: 0020_entity_reconciliation
Revises: 0019_invoice_stock_returns
"""
from alembic import op
import sqlalchemy as sa


revision = "0020_entity_reconciliation"
down_revision = "0019_invoice_stock_returns"
branch_labels = None
depends_on = None


def _sqlite_append_only(table: str) -> None:
    op.get_bind().exec_driver_sql(
        f"CREATE TRIGGER {table}_no_update BEFORE UPDATE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{table} are append-only'); END"
    )
    op.get_bind().exec_driver_sql(
        f"CREATE TRIGGER {table}_no_delete BEFORE DELETE ON {table} "
        f"BEGIN SELECT RAISE(ABORT, '{table} are append-only'); END"
    )


def upgrade():
    op.create_table(
        "entity_merges",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("entity_type", sa.String(length=12), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("request_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("source_snapshot", sa.JSON(), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("idempotency_key", name="uq_entity_merges_idempotency_key"),
        sa.CheckConstraint("entity_type IN ('owner', 'pet')", name="ck_entity_merges_type"),
        sa.CheckConstraint(
            "source_id > 0 AND target_id > 0 AND source_id <> target_id",
            name="ck_entity_merges_distinct_entities",
        ),
    )
    op.create_index(
        "ix_entity_merges_type_source_created",
        "entity_merges",
        ["entity_type", "source_id", "created_at"],
    )
    op.create_index(
        "ix_entity_merges_type_target_created",
        "entity_merges",
        ["entity_type", "target_id", "created_at"],
    )

    op.create_table(
        "entity_merge_moves",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("merge_id", sa.Integer(), nullable=False),
        sa.Column("table_key", sa.String(length=40), nullable=False),
        sa.Column("record_id", sa.Integer(), nullable=False),
        sa.Column("source_entity_id", sa.Integer(), nullable=False),
        sa.Column("target_entity_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["merge_id"], ["entity_merges.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint(
            "merge_id", "table_key", "record_id",
            name="uq_entity_merge_moves_record",
        ),
        sa.CheckConstraint(
            "table_key IN ('pets.owner_id', 'profile_photos.owner_id', 'visits.pet_id', "
            "'vaccinations.pet_id', 'followups.pet_id', 'hospitalizations.pet_id', "
            "'attachments.pet_id', 'profile_photos.pet_id')",
            name="ck_entity_merge_moves_table_key",
        ),
        sa.CheckConstraint(
            "record_id > 0 AND source_entity_id > 0 AND target_entity_id > 0",
            name="ck_entity_merge_moves_positive_ids",
        ),
        sa.CheckConstraint(
            "source_entity_id <> target_entity_id",
            name="ck_entity_merge_moves_distinct_entities",
        ),
    )
    op.create_index("ix_entity_merge_moves_merge_id", "entity_merge_moves", ["merge_id"])

    op.create_table(
        "entity_merge_reversals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("merge_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("request_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("reversed_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["merge_id"], ["entity_merges.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reversed_by"], ["users.id"], ondelete="RESTRICT"),
        sa.UniqueConstraint("merge_id", name="uq_entity_merge_reversals_merge_id"),
        sa.UniqueConstraint("idempotency_key", name="uq_entity_merge_reversals_idempotency_key"),
    )
    op.create_index(
        "ix_entity_merge_reversals_created",
        "entity_merge_reversals",
        ["created_at"],
    )

    bind = op.get_bind()
    if bind.dialect.name == "sqlite":
        for table in ("entity_merges", "entity_merge_moves", "entity_merge_reversals"):
            _sqlite_append_only(table)
    elif bind.dialect.name == "postgresql":
        bind.exec_driver_sql(
            "CREATE FUNCTION vetmed_reject_entity_merge_mutation() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN "
            "RAISE EXCEPTION 'entity reconciliation records are append-only'; "
            "RETURN OLD; END; $$"
        )
        for table in ("entity_merges", "entity_merge_moves", "entity_merge_reversals"):
            bind.exec_driver_sql(
                f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION vetmed_reject_entity_merge_mutation()"
            )


def downgrade():
    bind = op.get_bind()
    count = bind.exec_driver_sql(
        "SELECT (SELECT COUNT(*) FROM entity_merges) "
        "+ (SELECT COUNT(*) FROM entity_merge_moves) "
        "+ (SELECT COUNT(*) FROM entity_merge_reversals)"
    ).scalar_one()
    if count:
        raise RuntimeError(
            "Cannot downgrade entity reconciliation while merge or reversal ledger records exist"
        )

    if bind.dialect.name == "sqlite":
        for table in ("entity_merges", "entity_merge_moves", "entity_merge_reversals"):
            bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {table}_no_update")
            bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {table}_no_delete")
    elif bind.dialect.name == "postgresql":
        for table in ("entity_merges", "entity_merge_moves", "entity_merge_reversals"):
            bind.exec_driver_sql(f"DROP TRIGGER IF EXISTS {table}_append_only ON {table}")
        bind.exec_driver_sql("DROP FUNCTION IF EXISTS vetmed_reject_entity_merge_mutation()")

    op.drop_index("ix_entity_merge_reversals_created", table_name="entity_merge_reversals")
    op.drop_table("entity_merge_reversals")
    op.drop_index("ix_entity_merge_moves_merge_id", table_name="entity_merge_moves")
    op.drop_table("entity_merge_moves")
    op.drop_index("ix_entity_merges_type_target_created", table_name="entity_merges")
    op.drop_index("ix_entity_merges_type_source_created", table_name="entity_merges")
    op.drop_table("entity_merges")
