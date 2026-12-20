"""Index login-attempt throttle lookups.

Revision ID: 0016_login_attempt_indexes
Revises: 0015_restrict_anesthesia_visit
"""
from alembic import op
from sqlalchemy import inspect

revision = "0016_login_attempt_indexes"
down_revision = "0015_restrict_anesthesia_visit"
branch_labels = None
depends_on = None

INDEXES = (
    ("ix_login_attempts_ip_attempted_at", ["ip_address", "attempted_at"]),
    ("ix_login_attempts_username_ip_attempted_at", ["username", "ip_address", "attempted_at"]),
)


def upgrade():
    # The initial migration builds its table set from current ORM metadata.
    # On a fresh database that can create these indexes before this revision runs.
    existing = {item["name"] for item in inspect(op.get_bind()).get_indexes("login_attempts")}
    for name, columns in INDEXES:
        if name not in existing:
            op.create_index(name, "login_attempts", columns, unique=False)


def downgrade():
    existing = {item["name"] for item in inspect(op.get_bind()).get_indexes("login_attempts")}
    for name, _columns in reversed(INDEXES):
        if name in existing:
            op.drop_index(name, table_name="login_attempts")
