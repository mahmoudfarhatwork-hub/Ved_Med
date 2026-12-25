"""Add contact and job fields to user accounts.

Revision ID: 0018_user_profile_details
Revises: 0017_login_throttle_indexes
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect, text

revision = "0018_user_profile_details"
down_revision = "0017_login_throttle_indexes"
branch_labels = None
depends_on = None

COLUMNS = (
    ("email", sa.Column("email", sa.String(length=160), nullable=True)),
    ("phone", sa.Column("phone", sa.String(length=32), nullable=True)),
    ("job_title", sa.Column("job_title", sa.String(length=120), nullable=True)),
    ("department", sa.Column("department", sa.String(length=120), nullable=True)),
)
EMAIL_INDEX = "uq_users_email_lower"


def upgrade():
    bind = op.get_bind()
    if not inspect(bind).has_table("users"):
        raise RuntimeError("User profile migration cannot continue: users table is missing")
    existing_columns = {column["name"] for column in inspect(bind).get_columns("users")}
    for name, column in COLUMNS:
        if name not in existing_columns:
            op.add_column("users", column)

    # The API normalizes new email addresses to lowercase. This index also
    # prevents case-only duplicates from direct writes and concurrent creates.
    if bind.dialect.name == "sqlite":
        index_exists = bind.execute(
            text("SELECT 1 FROM sqlite_master WHERE type='index' AND name=:name"),
            {"name": EMAIL_INDEX},
        ).first() is not None
    elif bind.dialect.name == "postgresql":
        index_exists = bind.execute(
            text("SELECT 1 FROM pg_indexes WHERE schemaname=current_schema() AND indexname=:name"),
            {"name": EMAIL_INDEX},
        ).first() is not None
    else:
        index_exists = EMAIL_INDEX in {
            index["name"] for index in inspect(bind).get_indexes("users")
        }
    if not index_exists:
        op.create_index(
            EMAIL_INDEX,
            "users",
            [sa.text("lower(email)")],
            unique=True,
            sqlite_where=sa.text("email IS NOT NULL"),
            postgresql_where=sa.text("email IS NOT NULL"),
        )


def downgrade():
    bind = op.get_bind()
    if not inspect(bind).has_table("users"):
        return
    if bind.dialect.name == "sqlite":
        index_exists = bind.execute(
            text("SELECT 1 FROM sqlite_master WHERE type='index' AND name=:name"),
            {"name": EMAIL_INDEX},
        ).first() is not None
    elif bind.dialect.name == "postgresql":
        index_exists = bind.execute(
            text("SELECT 1 FROM pg_indexes WHERE schemaname=current_schema() AND indexname=:name"),
            {"name": EMAIL_INDEX},
        ).first() is not None
    else:
        index_exists = EMAIL_INDEX in {
            index["name"] for index in inspect(bind).get_indexes("users")
        }
    if index_exists:
        bind.exec_driver_sql(f"DROP INDEX IF EXISTS {EMAIL_INDEX}")
    existing_columns = {column["name"] for column in inspect(bind).get_columns("users")}
    for name, _column in reversed(COLUMNS):
        if name in existing_columns:
            op.drop_column("users", name)
