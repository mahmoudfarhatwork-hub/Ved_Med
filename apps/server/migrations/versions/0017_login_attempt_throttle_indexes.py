"""Add composite indexes for failed login throttle lookups.

Revision ID: 0017_login_attempt_throttle_indexes
Revises: 0016_login_attempt_ip_index
"""
from alembic import op
from sqlalchemy import inspect

revision = "0017_login_attempt_throttle_indexes"
down_revision = "0016_login_attempt_ip_index"
branch_labels = None
depends_on = None

INDEXES = (
    ("ix_login_attempts_ip_attempted_at", ["ip_address", "attempted_at"]),
    ("ix_login_attempts_username_ip_attempted_at", ["username", "ip_address", "attempted_at"]),
)


def upgrade():
    bind = op.get_bind()
    existing = {item["name"] for item in inspect(bind).get_indexes("login_attempts")}
    for name, columns in INDEXES:
        if name not in existing:
            op.create_index(name, "login_attempts", columns, unique=False)


def downgrade():
    bind = op.get_bind()
    existing = {item["name"] for item in inspect(bind).get_indexes("login_attempts")}
    for name, _columns in reversed(INDEXES):
        if name in existing:
            op.drop_index(name, table_name="login_attempts")
