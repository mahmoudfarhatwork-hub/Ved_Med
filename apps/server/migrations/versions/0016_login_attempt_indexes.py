"""Index login-attempt throttle lookups.

Revision ID: 0016_login_attempt_indexes
Revises: 0015_restrict_anesthesia_visit
"""
from alembic import op

revision = "0016_login_attempt_indexes"
down_revision = "0015_restrict_anesthesia_visit"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_login_attempts_ip_attempted_at",
        "login_attempts",
        ["ip_address", "attempted_at"],
        unique=False,
    )
    op.create_index(
        "ix_login_attempts_username_ip_attempted_at",
        "login_attempts",
        ["username", "ip_address", "attempted_at"],
        unique=False,
    )


def downgrade():
    op.drop_index("ix_login_attempts_username_ip_attempted_at", table_name="login_attempts")
    op.drop_index("ix_login_attempts_ip_attempted_at", table_name="login_attempts")
